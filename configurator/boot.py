#!/usr/bin/env python3
"""
Get the sound card ready for the audio server at boot, in one step.

Does the work of config-detect, volume-restore and the card lookup of
aas-config in one process: find the card, make sure it has a volume control,
set the volume and read it back. The audio server must only start after this
has succeeded, as many cards power up at full volume.

The card found last is remembered. While the same card is present, nothing is
detected again.

This module is imported at every boot: keep its imports light, and import
everything that only detection needs inside the functions that need it.
"""

import json
import logging
import os
import re
import subprocess
import sys
import time

STATE_FILE = "/var/lib/hifiberry/boot-card.json"
REBOOT_FILE = "/var/lib/hifiberry/boot-card-reboots"
RUN_DIR = "/run/hifiberry"
CONFIG_TXT = "/boot/firmware/config.txt"
ALSA_CARDS = "/proc/asound/cards"
ALSA_STATE = "/var/lib/alsa/asound.state"
HAT_DIR = "/proc/device-tree/hat"

STATE_VERSION = 1
CARD_TIMEOUT = 5
CONTROL_TIMEOUT = 2
# The control of a DSP board is made by sigmatcpserver once it is up.
DSP_CONTROL_TIMEOUT = 15
DSP_CONTROL = "DSPVolume"
SOFTVOL = "Softvol"
HEADPHONE = "Headphone"

# Used while no volume has been stored. In dB, as percentages mean different
# levels on different cards.
SAFE_DB = -40.0
# Restarts in a row to apply a changed overlay, before giving up.
MAX_REBOOTS = 2

CARD_COMMENT = "# HiFiBerry card:"
DETECTION_DISABLED = "# HiFiBerry sound detection disabled"


class BootError(Exception):
    """The card is not safe to play on; the message says why."""


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".new"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _remove(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


# --- What is there -----------------------------------------------------------

def alsa_card():
    """(index, driver name) of the HiFiBerry ALSA card, or None."""
    for m in re.finditer(r"^\s*(\d+)\s+\[[^\]]*\]:\s*(.*)$", _read(ALSA_CARDS), re.M):
        if "hifiberry" in m.group(2).lower():
            return int(m.group(1)), m.group(2).split(" - ", 1)[-1].strip()
    return None


def wait_for_alsa_card(timeout):
    deadline = time.monotonic() + timeout
    while True:
        card = alsa_card()
        if card or time.monotonic() >= deadline:
            return card
        time.sleep(0.05)


def configured():
    """What config.txt says: the HiFiBerry overlays, and a pinned card.

    The card comment alone is no pin: detection writes it as well.
    """
    overlays, comment, disabled = [], None, False
    for line in _read(CONFIG_TXT).splitlines():
        line = line.strip()
        if line.startswith("dtoverlay=hifiberry"):
            overlays.append(line.split("=", 1)[1])
        elif line.startswith(CARD_COMMENT):
            comment = comment or line[len(CARD_COMMENT):].strip()
        elif line == DETECTION_DISABLED:
            disabled = True
    return overlays, ("config.txt: %s" % (comment or "") if disabled else None)


def pinned(db, from_config_txt):
    """What the user has fixed the card to, or None if it is detected."""
    name = db.get("soundcard.name")
    return "database: %s" % name if name else from_config_txt


# --- Which card it is --------------------------------------------------------

def load_state():
    try:
        state = json.loads(_read(STATE_FILE))
        if state["version"] == STATE_VERSION and state["card"]["name"]:
            return state
    except (ValueError, KeyError, TypeError):
        pass
    return None


def forget_card():
    """Make the next boot detect the card again."""
    try:
        _remove(STATE_FILE)
        _remove(REBOOT_FILE)
    except OSError as e:
        logging.warning("Could not remove the remembered card: %s", e)


def definition(name):
    """The card definition for a detected name, or None."""
    from configurator.soundcard import SOUND_CARD_DEFINITIONS
    # Several cards can share an overlay: "DAC+ Light/DAC+ Zero/MiniAmp".
    for candidate in [name] + [part.strip() for part in name.split("/")]:
        if candidate in SOUND_CARD_DEFINITIONS:
            return candidate, SOUND_CARD_DEFINITIONS[candidate]
        for card, attributes in SOUND_CARD_DEFINITIONS.items():
            if candidate in attributes.get("aliases", []):
                return card, attributes
    return None


def wait_for_dsp_service(timeout=10):
    """Detection asks sigmatcpserver which DSP there is; let it start."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = subprocess.run(["systemctl", "is-active", "sigmatcpserver.service"],
                               capture_output=True, text=True).stdout.strip()
        if state != "activating":
            return
        time.sleep(0.2)


def detect(pin):
    """Run the full detection and write config.txt. Returns the card."""
    from configurator.soundcard_detector import SoundcardDetector
    wait_for_dsp_service()
    # The PCM5102 cards cannot be told from a DSP board by their driver, so
    # they are only looked for when nothing else was found.
    for include_pcm5102 in (False, True):
        detector = SoundcardDetector(config_file=CONFIG_TXT,
                                     include_pcm5102=include_pcm5102)
        detector.detect_card(ignore_pin=pin is None)
        if detector.detected_card:
            break
    else:
        raise BootError("no HiFiBerry sound card found")

    if detector.configure_card():
        count = _read(REBOOT_FILE).strip()
        reboots = int(count) if count.isdigit() else 0
        if reboots >= MAX_REBOOTS:
            raise BootError("the settings for %s need a restart" % detector.detected_card)
        _write(REBOOT_FILE, "%d\n" % (reboots + 1))
        subprocess.run(["systemctl", "--no-block", "reboot"], check=False)
        raise BootError("restarting to apply the settings for %s" % detector.detected_card)

    found = definition(detector.detected_card)
    if not found:
        raise BootError("unknown sound card %s" % detector.detected_card)
    name, attributes = found
    return {
        "name": name,
        "volume_control": attributes.get("volume_control"),
        "headphone_volume_control": attributes.get("headphone_volume_control"),
        "output_channels": attributes.get("output_channels", 2),
        "input_channels": attributes.get("input_channels", 0),
        "features": attributes.get("features", []),
        "hat_name": attributes.get("hat_name"),
        "supports_dsp": attributes.get("supports_dsp", False),
        "card_type": attributes.get("card_type", []),
    }


# --- Volume ------------------------------------------------------------------

def _amixer(index, *args):
    return subprocess.run(["amixer", "-c", str(index), *args],
                          capture_output=True, text=True, timeout=10,
                          env={**os.environ, "LC_ALL": "C"})


def levels(index, control):
    """([percent, ...], [dB, ...]) of a playback control, or None."""
    result = _amixer(index, "sget", control)
    if result.returncode != 0:
        return None
    return ([int(v) for v in re.findall(r"\[(\d+)%\]", result.stdout)],
            [float(v) for v in re.findall(r"\[(-?\d+(?:\.\d+)?)dB\]", result.stdout)])


def wait_for_control(index, control, timeout):
    deadline = time.monotonic() + timeout
    while levels(index, control) is None:
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.2)
    return True


def ensure_control(index, card):
    """The name of the card's volume control, created if it has none."""
    control = card["volume_control"]
    if control:
        timeout = DSP_CONTROL_TIMEOUT if control == DSP_CONTROL else CONTROL_TIMEOUT
        return control if wait_for_control(index, control, timeout) else None
    if levels(index, SOFTVOL) is None:
        from configurator.soundcard import Soundcard
        if not Soundcard(name=card["name"]).create_dummy_alsa_control(SOFTVOL):
            return None
    return SOFTVOL


def set_percent(index, control, percent):
    _amixer(index, "sset", control, "%d%%" % percent)
    now = levels(index, control)
    if not now or not now[0] or any(abs(v - percent) > 1 for v in now[0]):
        raise BootError("%s could not be set to %d%%" % (control, percent))
    logging.info("%s set to %d%%", control, percent)


def set_safe(index, control):
    _amixer(index, "sset", control, "--", "%gdB" % SAFE_DB)
    now = levels(index, control)
    if not now or not now[1] or any(v > SAFE_DB + 1 for v in now[1]):
        raise BootError("%s could not be set to %g dB" % (control, SAFE_DB))
    logging.info("%s set to %g dB, no volume stored for it", control, SAFE_DB)


def set_volume(index, control, stored, stored_control):
    """Set the stored volume, or a safe one, and make sure it took effect."""
    try:
        percent = float(stored)
    except (TypeError, ValueError):
        percent = None
    # The same percentage can be far louder on another control.
    if percent is None or not 0 <= percent <= 100 or stored_control != control:
        set_safe(index, control)
    else:
        set_percent(index, control, int(percent))


def restore_alsa_state(index):
    """The other mixer settings of the card. This may change the volume."""
    if os.path.exists(ALSA_STATE):
        subprocess.run(["alsactl", "restore", str(index)], check=False,
                       capture_output=True, timeout=10)


# --- The whole thing ---------------------------------------------------------

def run():
    from configurator.configdb import ConfigDB
    db = ConfigDB()
    overlays, fixed = configured()
    pin = pinned(db, fixed)
    # Without an overlay no card can show up, and this is a first boot.
    alsa = wait_for_alsa_card(CARD_TIMEOUT if overlays or os.path.isdir(HAT_DIR) else 0)

    state = load_state()
    remembered = bool(state and alsa and state["alsa"] == alsa[1]
                      and state["overlays"] == overlays and state["pin"] == pin)
    if remembered:
        card = state["card"]
        logging.info("Sound card: %s, as before", card["name"])
    else:
        card = detect(pin)
        logging.info("Sound card: %s", card["name"])

    if not alsa:
        raise BootError("%s is configured, but its driver found no card" % card["name"])
    index = alsa[0]
    restore_alsa_state(index)
    control = ensure_control(index, card)
    if not control and remembered:
        # Not the card it was, although it uses the same driver.
        logging.warning("%s has no volume control, detecting again", card["name"])
        card, remembered = detect(pin), False
        control = ensure_control(index, card)
    if not control:
        raise BootError("%s has no volume control" % card["name"])

    set_volume(index, control, db.get("system.volume"), db.get("system.volume.control"))
    headphone = card.get("headphone_volume_control")
    if not headphone and levels(index, HEADPHONE) is not None:
        headphone = HEADPHONE
    if headphone:
        set_volume(index, headphone, db.get("system.volume.headphone"),
                   db.get("system.volume.headphone.control"))

    if not remembered:
        _write(STATE_FILE, json.dumps({
            "version": STATE_VERSION, "alsa": alsa[1],
            "overlays": configured()[0], "pin": pin, "card": card}, indent=2) + "\n")
    _remove(REBOOT_FILE)
    return {**card, "hardware_index": index}


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if len(sys.argv) > 1:
        print(__doc__.strip())
        sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
    soundcard_file = os.path.join(RUN_DIR, "soundcard.json")
    status_file = os.path.join(RUN_DIR, "config-boot.json")
    _remove(soundcard_file)
    try:
        card = run()
    except Exception as e:
        if not isinstance(e, BootError):
            logging.exception("Unexpected error")
        logging.error("No sound: %s", e)
        _write(status_file, json.dumps({"ok": False, "reason": str(e)}) + "\n")
        sys.exit(1)
    _write(soundcard_file, json.dumps({"soundcard": card}, indent=2) + "\n")
    _write(status_file, json.dumps({"ok": True}) + "\n")


if __name__ == "__main__":
    main()
