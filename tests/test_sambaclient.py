"""The search for network shares, with a stand-in for hifiberry-smb."""
import ipaddress
import json
import sys

import pytest

pytest.importorskip("netifaces")
from configurator import sambaclient


@pytest.fixture
def program(tmp_path, monkeypatch):
    """program(answer) installs a stand-in; its .calls() are (arguments, input)."""
    log = tmp_path / "log"

    def install(answer, code=0):
        path = tmp_path / "hifiberry-smb"
        path.write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            f"open({str(log)!r}, 'a').write(json.dumps([sys.argv[1:], sys.stdin.read()]) + '\\n')\n"
            f"print({answer if isinstance(answer, str) else json.dumps(answer)!r})\nsys.exit({code})\n")
        path.chmod(0o755)
        monkeypatch.setattr(sambaclient, "PROGRAM", str(path))

    install.calls = lambda: [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return install


SHARES = {"version": "SMB3", "dialect": "3.1.1",
          "shares": [{"name": "Music Files", "comment": "Größe"}]}


def test_servers_keep_the_documented_fields(program, monkeypatch):
    program({"servers": [{"ip": "192.0.2.9", "name": "NAS", "workgroup": "HOME"}]})
    monkeypatch.setattr(sambaclient, "get_local_networks",
                        lambda: [(ipaddress.IPv4Network("192.0.2.0/24"), "eth0")])
    assert sambaclient.list_all_servers() == [{
        "ip": "192.0.2.9", "name": "NAS", "hostname": "NAS", "workgroup": "HOME",
        "is_file_server": True, "services": ["File Server"],
        "local_network": "192.0.2.0/24", "interface": "eth0"}]


def test_password_goes_through_standard_input(program):
    program(SHARES)
    shares, version = sambaclient.list_smb_shares("nas", "anna", "s=1 ")
    assert version == "SMB3"
    assert shares == [{"name": "Music Files", "type": "Disk", "comment": "Größe"}]
    assert program.calls() == [[["shares", "nas", "--login"], "username=anna\npassword=s=1 \n"]]


def test_guest(program):
    program(SHARES)
    assert sambaclient.check_smb_connection("nas") == (True, None)
    assert program.calls() == [[["shares", "nas"], ""]]


def test_credentials_file(program, tmp_path):
    program(SHARES)
    (tmp_path / "cred").write_text("username=anna\npassword=x\n")
    assert sambaclient.check_smb_connection("nas", credentials_file=str(tmp_path / "cred"))[0]
    assert program.calls()[0][1] == "username=anna\npassword=x\n"
    assert not sambaclient.check_smb_connection("nas", credentials_file="/nonexistent")[0]


def test_refused_login(program):
    program({"error": {"code": "login_failed", "message": "Authentication failed"}}, code=1)
    assert sambaclient.check_smb_connection("nas", "anna", "x") == (False, "Authentication failed")
    assert sambaclient.list_smb_shares("nas", "anna", "x") == ([], "Unknown")


@pytest.mark.parametrize("server,user", [("--version", None), ("nas", "a\npassword=b")])
def test_odd_input_is_not_passed_on(program, server, user):
    program(SHARES)
    assert not sambaclient.check_smb_connection(server, user, "x")[0]
    assert program.calls() == []


def test_missing_or_broken_program(program, monkeypatch):
    program("no json")
    assert sambaclient.check_smb_connection("nas") == (False, f"{sambaclient.PROGRAM} failed")
    monkeypatch.setattr(sambaclient, "PROGRAM", "hifiberry-smb-missing")
    assert not sambaclient.check_smb_connection("nas")[0]
    with pytest.raises(RuntimeError):
        sambaclient.list_all_servers()
