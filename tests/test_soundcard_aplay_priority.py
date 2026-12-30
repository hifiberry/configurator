"""aplay-priority detection when one overlay belongs to several cards.

DAC+ ADC Pro and DAC2 ADC Pro both load hifiberry-dacplusadcpro, so the
overlay aplay reports maps to the joined name "DAC+ ADC Pro/DAC2 ADC Pro".
That used to match nothing in SOUND_CARD_DEFINITIONS and fall back to the
standard detection, whose I2C probe (it only works as root) answered
"DAC+/Amp2": a card with a different overlay and no ADC.
"""

from unittest.mock import patch

import pytest

from configurator import soundcard as sc
from configurator import soundcard_detector as sd
from configurator.soundcard import Soundcard
from configurator.soundcard_detector import SoundcardDetector

APLAY_ADCPRO = (
    "**** List of PLAYBACK Hardware Devices ****\n"
    "card 0: sndrpihifiberry [snd_rpi_hifiberry_dacplusadcpro], device 0: "
    "HiFiBerry DAC+ADC Pro HiFi pcm512x-hifi-0 [HiFiBerry DAC+ADC Pro HiFi pcm512x-hifi-0]\n"
)
APLAY_AMP4PRO = APLAY_ADCPRO.replace("dacplusadcpro", "amp4pro")
APLAY_DAC = (
    "**** List of PLAYBACK Hardware Devices ****\n"
    "card 0: sndrpihifiberry [snd_rpi_hifiberry_dac], device 0: "
    "HifiBerry DAC HiFi pcm5102a-hifi-0 [HifiBerry DAC HiFi pcm5102a-hifi-0]\n"
)
APLAY_DACPLUS = APLAY_ADCPRO.replace("dacplusadcpro", "dacplus")
APLAY_NONE = (
    "**** List of PLAYBACK Hardware Devices ****\n"
    "card 0: Generic [HD-Audio Generic], device 0: ALC generic [ALC generic]\n"
)


def _detect(aplay, i2c_card, hat_product=None, standard=None,
            configdb_card=None, comment_card=None, config_txt=()):
    """Run aplay-priority detection with every hardware source faked."""

    class FakeConfigDB:
        def get(self, key, default=None):
            return configdb_card if key == "soundcard.name" else default

    class FakeConfigTxt:
        lines = list(config_txt)

        def __init__(self, *args, **kwargs):
            pass

    def fake_detect_card(self, ignore_pin=False):
        self.detected_card = i2c_card

    hat = {"product": hat_product} if hat_product else {}
    with patch.object(sc.subprocess, "check_output", return_value=aplay), \
            patch.object(sd, "ConfigTxt", FakeConfigTxt), \
            patch.object(sd, "ConfigDB", FakeConfigDB), \
            patch.object(SoundcardDetector, "detect_from_config_txt_comment",
                         return_value=comment_card), \
            patch.object(SoundcardDetector, "detect_card", fake_detect_card), \
            patch.object(sc, "get_hat_info", return_value=hat), \
            patch.object(Soundcard, "_detect_card", return_value=standard) as fallback:
        card = Soundcard(prioritize_aplay=True)
    return card, fallback


def test_shared_overlay_ignores_i2c_guess_with_other_overlay():
    card, fallback = _detect(APLAY_ADCPRO, i2c_card="DAC+/Amp2")
    assert card.name == "DAC+ ADC Pro"
    assert card.input_channels == 2
    fallback.assert_not_called()


def test_shared_overlay_takes_candidate_named_by_other_evidence():
    card, fallback = _detect(APLAY_ADCPRO, i2c_card="DAC2 ADC Pro")
    assert card.name == "DAC2 ADC Pro"
    assert card.supports_dsp is True
    fallback.assert_not_called()


def test_shared_overlay_takes_candidate_named_by_hat_product():
    card, _ = _detect(APLAY_ADCPRO, i2c_card="DAC+/Amp2", hat_product="DAC2 ADC Pro")
    assert card.name == "DAC2 ADC Pro"


def test_unambiguous_overlay_is_unchanged():
    cards = [n for n, d in sc.SOUND_CARD_DEFINITIONS.items()
             if d.get("dtoverlay") == "hifiberry-amp4pro"]
    assert len(cards) == 1
    card, fallback = _detect(APLAY_AMP4PRO, i2c_card="DAC+/Amp2")
    assert card.name == cards[0]
    fallback.assert_not_called()


def test_no_aplay_card_falls_back_to_standard_detection():
    standard = {"name": "DAC+ ADC", **sc.SOUND_CARD_DEFINITIONS["DAC+ ADC"]}
    card, fallback = _detect(APLAY_NONE, i2c_card="DAC+/Amp2", standard=standard)
    assert card.name == "DAC+ ADC"
    fallback.assert_called_once()


# -- cards fixed by the user ------------------------------------------------
#
# Fixing a card in the WebUI writes ConfigDB and a config.txt comment. POST
# /soundcard/dtoverlay (System Tools in the WebUI) then rewrites the overlay
# without the comment, so only ConfigDB still names the card.

@pytest.mark.parametrize("aplay, overlay, pinned, volume_control", [
    # No HAT EEPROM: the overlay alone says "DAC+ Light", without a mixer, and
    # audiocontrol then has no volume control.
    (APLAY_DAC, "hifiberry-dac", "Beocreate 4-Channel Amplifier", "DSPVolume"),
    # dacplus-std and dacplus-pro load the same driver, so aplay cannot tell
    # these cards from a DAC+.
    (APLAY_DACPLUS, "hifiberry-dacplus-pro", "DAC2 Pro", "Digital"),
    (APLAY_DACPLUS, "hifiberry-dacplus-std", "Amp4", "Digital"),
    # An overlay parameter does not make it another card, neither one that only
    # the definition has nor one that only config.txt has.
    (APLAY_DACPLUS, "hifiberry-amp100", "Amp100", "Digital"),
    (APLAY_DACPLUS, "hifiberry-dacplus-std,slave", "Amp4", "Digital"),
])
def test_card_fixed_in_configdb_wins(aplay, overlay, pinned, volume_control):
    card, fallback = _detect(aplay, i2c_card=pinned, configdb_card=pinned,
                             config_txt=["[all]\n", f"dtoverlay={overlay}\n"])
    assert card.name == pinned
    assert card.volume_control == volume_control
    fallback.assert_not_called()


def test_configdb_wins_over_config_txt_comment():
    # Same order as in SoundcardDetector.detect_card().
    card, _ = _detect(APLAY_DAC, i2c_card=None,
                      configdb_card="Beocreate 4-Channel Amplifier",
                      comment_card="MiniAmp",
                      config_txt=["dtoverlay=hifiberry-dac\n"])
    assert card.name == "Beocreate 4-Channel Amplifier"


@pytest.mark.parametrize("config_txt", [
    ["dtoverlay=hifiberry-dacplusadcpro\n"],
    ["#dtoverlay=hifiberry-dac\n", "dtoverlay=hifiberry-dacplusadcpro\n"],
])
def test_configdb_card_does_not_outlive_its_overlay(config_txt):
    # The overlay was changed and the ConfigDB entry stayed behind: the loaded
    # driver is right, not the old choice.
    card, _ = _detect(APLAY_ADCPRO, i2c_card="Beocreate 4-Channel Amplifier",
                      configdb_card="Beocreate 4-Channel Amplifier",
                      config_txt=config_txt)
    assert card.name == "DAC+ ADC Pro"


def test_unknown_configdb_card_does_not_hide_the_comment():
    # An empty dtoverlay= is legal: it ends the parameters of the overlay above.
    card, _ = _detect(APLAY_DAC, i2c_card=None, configdb_card="Not a card",
                      comment_card="MiniAmp",
                      config_txt=["dtoverlay=hifiberry-dac\n", "dtoverlay=\n"])
    assert card.name == "MiniAmp"


def test_configdb_card_without_a_hifiberry_driver_is_left_to_standard_detection():
    # Same as for the config.txt comment: with no HiFiBerry driver loaded, this
    # path does not decide.
    _, fallback = _detect(APLAY_NONE, i2c_card=None,
                          configdb_card="Beocreate 4-Channel Amplifier",
                          config_txt=["dtoverlay=hifiberry-dac\n"])
    fallback.assert_called_once()
