#!/usr/bin/env python3
"""config-overlay: start with a read-only system partition.

With the RAM overlay on, changes to the system go to RAM and are gone after a
restart. Settings are kept in the settings area on the data partition. The
start itself is done by the fast-boot image: overlay-init with the overlay on,
and overlay-off once after it was switched off, to put the changes of /etc
into the real one. Both are set as init= on the kernel command line.
"""

import argparse
import glob
import json
import logging
import os
import re
import subprocess
import sys

from configurator import bootfiles

CMDLINE = "/boot/firmware/cmdline.txt"
INIT_ON = "/usr/lib/hifiberry/overlay-init"
INIT_OFF = "/usr/lib/hifiberry/overlay-off"
RUN_STATE = "/run/hifiberry/overlay.json"
DATA = "/persist"
MAINTENANCE = "/persist/overlay-maintenance"
PERSIST_D = "/usr/lib/hifiberry/persist.d"
MEMINFO = "/proc/meminfo"
MPD_CONF = "/home/*/etc/mpd.conf"
MIN_MEMORY_KB = 1200000     # leaves out the 1 GB models; also in overlay-init


class OverlayError(Exception):
    """The overlay cannot be switched; the message says why."""


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def unavailable_reason():
    """Why the overlay cannot be used on this device, or None."""
    if not (os.path.exists(INIT_ON) and os.path.exists(INIT_OFF)):
        return "not supported by this installation"
    match = re.search(r"^MemTotal:\s+(\d+)", _read(MEMINFO), re.M)
    if not match or int(match.group(1)) < MIN_MEMORY_KB:
        return "needs more than 1 GB of RAM"
    if not os.path.ismount(DATA):
        return "no settings area; it needs a card of at least 8 GB"
    return None


def warnings():
    """Folders in use that would lose their content at every restart."""
    kept = []
    for path in glob.glob(PERSIST_D + "/*.conf"):
        kept += [line.strip() for line in _read(path).splitlines() if line.startswith("/")]
    found = []
    for conf in glob.glob(MPD_CONF):
        home = os.path.dirname(os.path.dirname(conf))
        for key, value in re.findall(
                r'^\s*(playlist_directory|db_file|state_file|sticker_file)\s+"([^"]+)"',
                _read(conf), re.M):
            value = os.path.realpath(re.sub(r"^~", home, value))
            if not any(value == k or value.startswith(k + "/") for k in kept):
                found.append("%s in %s is outside the settings area: %s" % (key, conf, value))
    return found


def _init_setting():
    for token in _read(CMDLINE).split():
        if token.startswith("init="):
            return token[5:]
    return None


def status():
    """The state now, and what the next restart brings."""
    try:
        run = json.loads(_read(RUN_STATE) or "{}")
    except ValueError:
        run = {}
    active = run.get("overlay") == "active"
    init = _init_setting()
    enabled = init == INIT_ON
    reason = unavailable_reason()
    result = {
        "available": reason is None,
        "active": active,
        "enabled": enabled,
        "maintenance": os.path.exists(MAINTENANCE),
        # A start that failed to use the overlay is no reason to restart.
        "restart_required": (enabled != active and run.get("overlay") != "failed")
                            or (init == INIT_OFF and run.get("overlay") != "off"),
        "warnings": warnings() if reason is None else [],
    }
    if reason:
        result["unavailable_reason"] = reason
    if run.get("reason"):
        result["problem"] = run["reason"]
    return result


def _set_init(value):
    tokens = _read(CMDLINE).split()
    if not any(t.startswith("root=") for t in tokens):
        raise OverlayError("%s has no root= entry, not changing it" % CMDLINE)
    current = _init_setting()
    if current not in (None, INIT_ON, INIT_OFF):
        raise OverlayError("another init= is set in %s: %s" % (CMDLINE, current))
    if current == value:
        return
    tokens = [t for t in tokens if not t.startswith("init=")]
    bootfiles.write(CMDLINE, " ".join(tokens + ["init=" + value]) + "\n")


def _clear_maintenance():
    if os.path.exists(MAINTENANCE):
        os.unlink(MAINTENANCE)


def switch_on():
    """Use the overlay from the next start on."""
    reason = unavailable_reason()
    if reason:
        raise OverlayError("The RAM overlay is not available: " + reason)
    _set_init(INIT_ON)
    _clear_maintenance()


def switch_off(maintenance=False):
    """Start normally from the next start on, with all settings.

    maintenance: only for now, to install something.
    """
    current = _init_setting()
    if maintenance and current != INIT_ON and not os.path.exists(MAINTENANCE):
        raise OverlayError("The RAM overlay is not on, packages can be installed now")
    if maintenance:
        with open(MAINTENANCE, "w", encoding="utf-8") as f:
            f.flush()
            os.fsync(f.fileno())
    else:
        _clear_maintenance()
    if current == INIT_ON:
        _set_init(INIT_OFF)


def _print_status(state):
    if not state["available"]:
        print("RAM overlay: not available, " + state["unavailable_reason"])
    else:
        print("RAM overlay: " + ("on" if state["active"] else "off"))
    if state["maintenance"]:
        print("Maintenance: switched off for now, 'config-overlay on' ends it")
    if state["restart_required"]:
        print("After the next restart: " + ("on" if state["enabled"] else "off"))
    if "problem" in state:
        print("Problem at the last start: " + state["problem"])
    for warning in state["warnings"]:
        print("Warning: " + warning)


def main():
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(
        description="Keep the system partition read-only and changes in RAM. "
                    "Settings are kept.")
    parser.add_argument("command", nargs="?", default="status",
                        choices=["status", "on", "off", "maintenance"])
    parser.add_argument("--restart", action="store_true",
                        help="restart right away if the change needs it")
    parser.add_argument("--json", action="store_true", help="status as JSON")
    args = parser.parse_args()
    try:
        if args.command != "status" and os.geteuid() != 0:
            raise OverlayError("Run this as root")
        if args.command == "on":
            switch_on()
        elif args.command != "status":
            switch_off(maintenance=args.command == "maintenance")
    except (OverlayError, OSError, subprocess.CalledProcessError) as e:
        print(e, file=sys.stderr)
        return 1
    state = status()
    if args.json:
        print(json.dumps(state, indent=2))
    else:
        _print_status(state)
    if args.restart and args.command != "status" and state["restart_required"]:
        subprocess.run(["systemctl", "reboot"], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
