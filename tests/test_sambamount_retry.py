"""sambamount.service must try again if the network or the server is not ready.

It tried once per start. On a device that starts faster than its network, the
share then stayed missing until the next restart. A refused login is different:
trying again does not help, and some servers block a client that keeps trying.
"""

import configparser
from pathlib import Path
from unittest.mock import patch

import pytest

from configurator import sambamount

UNIT = (Path(__file__).resolve().parent.parent
        / "systemd" / "sambamount.service")

UNREACHABLE = "mount error(101): Network is unreachable"
DENIED = "mount error(13): Permission denied"


def _exit_status(*stderrs):
    """Run --mount-all with one share per message, '' for one that mounts."""
    mounts = [{"server": "nas", "share": f"s{i}", "mountpoint": f"/mnt/s{i}"}
              for i in range(len(stderrs))]
    results = [type("R", (), {"returncode": 32 if e else 0, "stderr": e,
                              "stdout": ""})() for e in stderrs]
    with patch.object(sambamount, "read_mount_config", return_value=mounts), \
         patch.object(sambamount, "is_mounted", return_value=False), \
         patch.object(sambamount.shutil, "which", return_value="/bin/mount"), \
         patch.object(sambamount.os, "makedirs"), \
         patch.object(sambamount.os.path, "exists", return_value=True), \
         patch.object(sambamount.subprocess, "run", side_effect=results), \
         patch("sys.argv", ["config-sambamount", "--mount-all"]), \
         pytest.raises(SystemExit) as stopped:
        sambamount.main()
    return stopped.value.code


def _service():
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read(UNIT)
    return parser["Service"]


def test_unit_tries_again_but_not_after_a_refused_login():
    service = _service()
    assert service.get("Restart") == "on-failure"
    assert (service.get("RestartPreventExitStatus")
            == str(sambamount.EXIT_LOGIN_REFUSED))


@pytest.mark.parametrize("stderrs, expected", [
    ([""], 0),
    ([], 0),
    ([UNREACHABLE], 1),
    ([DENIED], 3),
    (["", DENIED], 3),
    # One that can still succeed is enough to try again.
    ([DENIED, UNREACHABLE], 1),
])
def test_exit_status_tells_if_trying_again_can_help(stderrs, expected):
    assert _exit_status(*stderrs) == expected
