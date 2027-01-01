"""ble-provisioning.service must skip, not fail, on a device with a network.

The check ran as ExecStartPre=, where exit code 1 is a failure. Together with
Restart=on-failure, every device with a network started the service again every
30 s, for as long as it was up. As ExecCondition= the same exit code skips the
service, and systemd neither reports a failure nor starts it again.
"""

import configparser
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

UNIT = (Path(__file__).resolve().parent.parent
        / "systemd" / "ble-provisioning.service")


def _read(path):
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read(path)
    return parser


def test_network_check_skips_the_service_instead_of_failing_it():
    service = _read(UNIT)["Service"]
    assert "--check-network" in service.get("ExecCondition", "")
    assert "--check-network" not in service.get("ExecStartPre", "")


def test_network_check_waits_until_the_network_had_its_chance():
    # NetworkManager.service is up seconds before Wi-Fi has an address. A
    # check in between finds no network, and the server then starts on a
    # device with working Wi-Fi and stays on.
    unit = _read(UNIT)["Unit"]
    for key in ("After", "Wants"):
        assert "network-online.target" in unit.get(key, "").split(), key


def test_manual_start_overrides_the_network_check(tmp_path):
    # POST /ble/provisioning/start must work with a network, too. Its runtime
    # drop-in has to clear the directive that the unit uses for the check.
    flask = pytest.importorskip("flask")
    from configurator.handlers.ble_handler import BLEProvisioningHandler

    real_run = subprocess.run
    systemctl = []

    def fake_run(command, **kwargs):
        if command[0] == "systemctl":
            systemctl.append(command[1:])
            return subprocess.CompletedProcess(command, 0, "", "")
        redirected = [part.replace("/run/systemd/system", str(tmp_path))
                      for part in command]
        return real_run(redirected, **kwargs)

    with flask.Flask(__name__).app_context(), \
            patch("configurator.handlers.ble_handler.subprocess.run", fake_run):
        response = BLEProvisioningHandler().handle_start()

    assert response.get_json()["status"] == "success"
    assert systemctl == [["daemon-reload"], ["start", "ble-provisioning"]]
    override = _read(tmp_path / "ble-provisioning.service.d" / "manual.conf")
    checks = [key for key, value in _read(UNIT)["Service"].items()
              if "--check-network" in value]
    assert checks
    for key in checks:
        assert override["Service"].get(key) == ""
