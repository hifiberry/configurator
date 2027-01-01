"""config-boot: the card is only ready once its volume is set and confirmed."""

import json
import subprocess
import sys
import types

import pytest

from configurator import boot, configdb, soundcard, soundcard_detector

DRIVER = "snd_rpi_hifiberry_dacplus"
CARDS = f""" 0 [vc4hdmi0       ]: vc4-hdmi - vc4-hdmi-0
                      vc4-hdmi-0
 1 [sndrpihifiberry]: HifiberryDacp - {DRIVER}
                      {DRIVER}
"""
CONFIG = """[all]
# HiFiBerry card: DAC+/Amp2
dtoverlay=hifiberry-dacplus-std
force_eeprom_read=0
"""


class Mixer:
    """Stands in for amixer, alsactl and systemctl."""

    def __init__(self, controls):
        self.controls = dict(controls)      # name -> (percent, dB)
        self.stuck = False
        self.calls = []

    def run(self, cmd, **kwargs):
        self.calls.append(cmd)
        out, code = "", 0
        if cmd[0] == "amixer":
            name = cmd[4]
            if name not in self.controls:
                code = 1
            elif cmd[3] == "sset" and not self.stuck:
                value = cmd[-1]
                self.controls[name] = ((int(value[:-1]), -1.0) if value.endswith("%")
                                       else (30, float(value[:-2])))
            if not code:
                percent, db = self.controls[name]
                out = f"  Front Left: Playback 1 [{percent}%] [{db:.2f}dB] [on]\n" * 2
        elif cmd[:2] == ["systemctl", "is-active"]:
            out, code = "inactive\n", 3
        return subprocess.CompletedProcess(cmd, code, out, "")

    def ran(self, *start):
        return [c for c in self.calls if c[:len(start)] == list(start)]


@pytest.fixture
def pi(tmp_path, monkeypatch):
    """A device with a DAC+ that has been detected before."""
    for name in ("STATE_FILE", "REBOOT_FILE", "RUN_DIR", "CONFIG_TXT",
                 "ALSA_CARDS", "ALSA_STATE", "HAT_DIR"):
        monkeypatch.setattr(boot, name, str(tmp_path / name.lower()))
    for name in ("CARD_TIMEOUT", "CONTROL_TIMEOUT", "DSP_CONTROL_TIMEOUT"):
        monkeypatch.setattr(boot, name, 0)
    (tmp_path / "alsa_cards").write_text(CARDS)
    (tmp_path / "config_txt").write_text(CONFIG)
    values = {"system.volume": "55", "system.volume.control": "Digital"}
    monkeypatch.setattr(configdb, "ConfigDB", lambda: types.SimpleNamespace(get=values.get))
    mixer = Mixer({"Digital": (100, 0.0)})
    monkeypatch.setattr(boot.subprocess, "run", mixer.run)

    detected = types.SimpleNamespace(card="DAC+/Amp2", changed=False, runs=[])

    class Detector:
        def __init__(self, **kwargs):
            self.detected_card = None

        def detect_card(self, ignore_pin):
            detected.runs.append(ignore_pin)
            self.detected_card = detected.card

        def configure_card(self):
            return detected.changed

    monkeypatch.setattr(soundcard_detector, "SoundcardDetector", Detector)
    env = types.SimpleNamespace(path=tmp_path, values=values, mixer=mixer, detected=detected)
    env.remember = lambda **changes: (tmp_path / "state_file").write_text(json.dumps({
        "version": 1, "alsa": DRIVER, "overlays": ["hifiberry-dacplus-std"], "pin": None,
        "card": {"name": "DAC+/Amp2", "volume_control": "Digital",
                 "headphone_volume_control": None}, **changes}))
    env.remember()
    return env


def test_known_card_is_not_detected_again(pi):
    assert boot.run()["hardware_index"] == 1
    assert pi.detected.runs == []
    assert pi.mixer.controls["Digital"][0] == 55


@pytest.mark.parametrize("change", [
    {"alsa": "snd_rpi_hifiberry_digi"},
    {"overlays": ["hifiberry-digi"]},
    {"pin": "database: Amp100"},
    {"version": 0},
])
def test_anything_different_is_detected_again(pi, change):
    pi.remember(**change)
    boot.run()
    assert pi.detected.runs == [True]
    boot.run()
    assert pi.detected.runs == [True], "the new card was not remembered"


def test_damaged_state_file_is_ignored(pi):
    (pi.path / "state_file").write_text("{")
    boot.run()
    assert pi.detected.runs == [True]


def test_own_card_comment_is_no_pin_but_a_pinned_card_is(pi):
    assert boot.configured()[1] is None
    (pi.path / "config_txt").write_text(CONFIG + boot.DETECTION_DISABLED + "\n")
    boot.run()
    assert pi.detected.runs == [False]
    pi.values["soundcard.name"] = "DAC+/Amp2"
    boot.run()
    assert pi.detected.runs == [False, False]


def test_constants_match_the_modules_they_are_copied_from():
    from configurator.configtxt import HIFIBERRY_DETECTION_DISABLED
    assert boot.DETECTION_DISABLED == HIFIBERRY_DETECTION_DISABLED
    assert boot.CARD_COMMENT == soundcard_detector.HIFIBERRY_CARD_COMMENT_PREFIX


def test_first_boot_uses_a_safe_level(pi):
    pi.values.clear()
    boot.run()
    assert pi.mixer.controls["Digital"][1] == -40


def test_volume_of_another_control_is_not_applied(pi):
    pi.values["system.volume.control"] = "Softvol"
    boot.run()
    assert pi.mixer.controls["Digital"][1] == -40


@pytest.mark.parametrize("stored", ["55", None])
def test_volume_that_does_not_take_effect_is_an_error(pi, stored):
    pi.values["system.volume"] = stored
    pi.mixer.stuck = True
    with pytest.raises(boot.BootError, match="could not be set"):
        boot.run()


def test_volume_is_set_after_the_saved_mixer_state(pi):
    (pi.path / "alsa_state").write_text("")
    boot.run()
    last = pi.mixer.calls.index(["alsactl", "restore", "1"])
    assert all(pi.mixer.calls.index(c) > last for c in pi.mixer.ran("amixer", "-c", "1", "sset"))


def test_headphone_volume(pi):
    pi.mixer.controls["Headphone"] = (100, 0.0)
    boot.run()
    assert pi.mixer.controls["Headphone"][1] == -40
    pi.values.update({"system.volume.headphone": "20",
                      "system.volume.headphone.control": "Headphone"})
    boot.run()
    assert pi.mixer.controls["Headphone"][0] == 20


def test_missing_control_detects_once_more_then_fails(pi):
    pi.mixer.controls.clear()
    with pytest.raises(boot.BootError, match="no volume control"):
        boot.run()
    assert pi.detected.runs == [True]


def test_softvol_is_created_for_cards_without_a_control(pi, monkeypatch):
    pi.remember(card={"name": "Digi+", "volume_control": None})

    def create(self, name):
        pi.mixer.controls[name] = (100, 0.0)
        return True

    monkeypatch.setattr(soundcard.Soundcard, "create_dummy_alsa_control", create)
    boot.run()
    assert pi.mixer.controls["Softvol"][1] == -40


def test_no_card_or_another_card_is_an_error(pi):
    (pi.path / "alsa_cards").write_text(" 0 [Dongle]: USB-Audio - USB DAC\n    USB DAC\n")
    pi.detected.card = None
    with pytest.raises(boot.BootError, match="no HiFiBerry"):
        boot.run()
    assert pi.detected.runs == [True, True]


def test_new_overlay_restarts_but_not_forever(pi):
    pi.remember(version=0)
    pi.detected.changed = True
    for _ in range(boot.MAX_REBOOTS):
        with pytest.raises(boot.BootError, match="restarting"):
            boot.run()
    with pytest.raises(boot.BootError, match="need a restart"):
        boot.run()
    assert len(pi.mixer.ran("systemctl", "--no-block", "reboot")) == boot.MAX_REBOOTS
    pi.detected.changed = False
    boot.run()
    assert not (pi.path / "reboot_file").exists()


def test_main_reports_the_result(pi, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["config-boot"])
    boot.main()
    run = pi.path / "run_dir"
    assert json.loads((run / "soundcard.json").read_text())["soundcard"]["hardware_index"] == 1
    pi.mixer.stuck = True
    pi.values["system.volume"] = "10"
    with pytest.raises(SystemExit) as e:
        boot.main()
    assert e.value.code == 1
    assert not (run / "soundcard.json").exists()
    assert "Digital" in json.loads((run / "config-boot.json").read_text())["reason"]


def test_every_shipped_card_name_resolves():
    for name in soundcard.SOUND_CARD_DEFINITIONS:
        assert boot.definition(name)[0] == name
    assert boot.definition("DAC+ Zero/MiniAmp")[0] == "DAC+ Zero"
    assert boot.definition("nonsense") is None


def test_changing_the_card_keeps_the_eeprom_setting(tmp_path):
    config = tmp_path / "config.txt"
    config.write_text(CONFIG)
    detector = soundcard_detector.SoundcardDetector(
        config_file=str(config), reboot_file=str(tmp_path / "reboot"))
    detector.detected_card, detector.detected_overlay = "Digi+", "digi"
    assert detector.configure_card() is True
    assert "force_eeprom_read=0\n" in config.read_text()
    assert "dtoverlay=hifiberry-digi\n" in config.read_text()
    assert detector.configure_card() is False


def test_imports_stay_light():
    code = ("import sys, configurator.boot, configurator.configdb, configurator.soundcard_detector\n"
            "heavy = {'flask', 'requests', 'urllib3', 'cryptography'} & set(sys.modules)\n"
            "sys.exit(' '.join(sorted(heavy)) or 0)")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
