"""config-overlay and the helper that writes to the boot partition."""

import json
import os
import subprocess
import types

import pytest

from configurator import bootfiles, overlay
from configurator.handlers import system_handler

CMDLINE = "console=tty1 root=PARTUUID=12-02 rootwait quiet"


@pytest.fixture
def pi(tmp_path, monkeypatch):
    """A device that supports the overlay, started normally."""
    names = {"CMDLINE": "cmdline.txt", "INIT_ON": "overlay-init", "INIT_OFF": "overlay-off",
             "RUN_STATE": "overlay.json", "MAINTENANCE": "maintenance", "PERSIST_D": "persist.d",
             "MEMINFO": "meminfo", "MPD_CONF": "home/etc/mpd.conf"}
    for name, file in names.items():
        monkeypatch.setattr(overlay, name, str(tmp_path / file))
    (tmp_path / "cmdline.txt").write_text(CMDLINE + "\n")
    (tmp_path / "overlay-init").touch()
    (tmp_path / "overlay-off").touch()
    (tmp_path / "meminfo").write_text("MemTotal:        1892864 kB\nMemFree: 1 kB\n")
    (tmp_path / "persist.d").mkdir()
    (tmp_path / "persist.d" / "image.conf").write_text("# kept\n/var/lib/mpd\n")
    monkeypatch.setattr(overlay.os.path, "ismount", lambda p: True)

    def started(state=None, reason=""):
        if state:
            (tmp_path / "overlay.json").write_text(
                json.dumps({"overlay": state, "reason": reason}))
        else:
            (tmp_path / "overlay.json").unlink(missing_ok=True)

    return types.SimpleNamespace(
        path=tmp_path, started=started,
        cmdline=lambda: (tmp_path / "cmdline.txt").read_text())


def on_line(pi):
    return "%s init=%s\n" % (CMDLINE, pi.path / "overlay-init")


def off_line(pi):
    return "%s init=%s\n" % (CMDLINE, pi.path / "overlay-off")


def test_off_by_default(pi):
    state = overlay.status()
    assert state["available"] and not state["enabled"] and not state["active"]
    assert not state["restart_required"] and state["warnings"] == []


def test_on_needs_a_restart_until_it_is_active(pi):
    overlay.switch_on()
    assert pi.cmdline() == on_line(pi)
    assert overlay.status()["restart_required"]
    pi.started("active")
    assert overlay.status()["active"] and not overlay.status()["restart_required"]


def test_on_twice_changes_nothing(pi):
    overlay.switch_on()
    overlay.switch_on()
    assert pi.cmdline() == on_line(pi)


def test_off_merges_etc_at_the_next_start(pi):
    overlay.switch_on()
    pi.started("active")
    overlay.switch_off()
    assert pi.cmdline() == off_line(pi)
    assert overlay.status()["restart_required"]


def test_off_when_already_off_changes_nothing(pi):
    overlay.switch_off()
    assert pi.cmdline() == CMDLINE + "\n"
    assert not overlay.status()["restart_required"]


def test_on_again_before_the_restart(pi):
    overlay.switch_on()
    pi.started("active")
    overlay.switch_off()
    overlay.switch_on()
    assert pi.cmdline() == on_line(pi)
    assert not overlay.status()["restart_required"]


def test_failed_start_is_reported_and_asks_for_no_restart(pi):
    overlay.switch_on()
    pi.started("failed", "no RAM disk")
    state = overlay.status()
    assert state["problem"] == "no RAM disk"
    assert not state["active"] and not state["restart_required"]


def test_failed_merge_is_reported(pi):
    overlay.switch_on()
    overlay.switch_off()
    pi.started("off", "cannot replace /etc")
    state = overlay.status()
    assert state["problem"] == "cannot replace /etc" and not state["restart_required"]


def test_maintenance_until_switched_on_again(pi):
    overlay.switch_on()
    pi.started("active")
    overlay.switch_off(maintenance=True)
    assert pi.cmdline() == off_line(pi)
    assert overlay.status()["maintenance"]
    overlay.switch_on()
    assert not overlay.status()["maintenance"]


def test_switching_off_ends_maintenance(pi):
    overlay.switch_on()
    overlay.switch_off(maintenance=True)
    overlay.switch_off()
    assert not overlay.status()["maintenance"]


def test_maintenance_without_overlay_is_refused(pi):
    with pytest.raises(overlay.OverlayError, match="not on"):
        overlay.switch_off(maintenance=True)
    assert not (pi.path / "maintenance").exists()


@pytest.mark.parametrize("change, reason", [
    (lambda pi, mp: (pi.path / "meminfo").write_text("MemTotal: 945000 kB\n"), "RAM"),
    (lambda pi, mp: mp.setattr(overlay.os.path, "ismount", lambda p: False), "settings area"),
    (lambda pi, mp: (pi.path / "overlay-init").unlink(), "not supported"),
])
def test_not_available(pi, monkeypatch, change, reason):
    change(pi, monkeypatch)
    assert reason in overlay.status()["unavailable_reason"]
    with pytest.raises(overlay.OverlayError, match=reason):
        overlay.switch_on()
    assert pi.cmdline() == CMDLINE + "\n"


@pytest.mark.parametrize("line", ["", "quiet", CMDLINE + " init=/bin/sh"])
def test_unexpected_cmdline_is_left_alone(pi, line):
    (pi.path / "cmdline.txt").write_text(line)
    with pytest.raises(overlay.OverlayError):
        overlay.switch_on()
    assert pi.cmdline() == line


@pytest.mark.parametrize("folder, kept", [
    ("/var/lib/mpd/playlists", True), ("/var/lib/mpd", True),
    ("/var/lib/mpd-other", False), ("/data/playlists", False),
    ("/var/lib/mpd/../other", False)])
def test_warns_about_playlists_that_would_be_lost(pi, folder, kept):
    conf = pi.path / "home" / "etc" / "mpd.conf"
    conf.parent.mkdir(parents=True)
    conf.write_text('#playlist_directory "/nowhere"\nplaylist_directory\t"%s"\n' % folder)
    assert bool(overlay.status()["warnings"]) != kept


def test_boot_file_keeps_the_previous_version(tmp_path):
    path = tmp_path / "config.txt"
    path.write_text("old")
    bootfiles.write(str(path), "new")
    assert path.read_text() == "new"
    assert (tmp_path / "config.txt.backup").read_text() == "old"
    assert not (tmp_path / "config.txt.new").exists()


@pytest.mark.parametrize("fails", [False, True])
def test_boot_partition_is_read_only_again(tmp_path, monkeypatch, fails):
    path = tmp_path / "config.txt"
    path.write_text("old")
    calls = []
    monkeypatch.setattr(bootfiles.os.path, "ismount", lambda p: p == str(tmp_path))
    monkeypatch.setattr(bootfiles.os, "statvfs",
                        lambda p: types.SimpleNamespace(f_flag=os.ST_RDONLY))
    monkeypatch.setattr(bootfiles.subprocess, "run", lambda cmd, **k: calls.append(cmd) or
                        subprocess.CompletedProcess(cmd, 0, "", ""))
    if fails:
        monkeypatch.setattr(bootfiles.os, "replace",
                            lambda a, b: (_ for _ in ()).throw(OSError("full")))
        with pytest.raises(OSError):
            bootfiles.write(str(path), "new")
        assert path.read_text() == "old" and not (tmp_path / "config.txt.new").exists()
    else:
        bootfiles.write(str(path), "new")
    assert [c[2] for c in calls] == ["remount,rw", "remount,ro"]


@pytest.fixture
def client(pi, monkeypatch):
    flask = pytest.importorskip("flask")
    monkeypatch.setattr(system_handler, "jsonify", flask.jsonify)
    monkeypatch.setattr(system_handler, "request", flask.request)
    app = flask.Flask(__name__)
    handler = system_handler.SystemHandler()
    app.add_url_rule("/o", "get", handler.handle_get_overlay, methods=["GET"])
    app.add_url_rule("/o", "set", handler.handle_set_overlay, methods=["POST"])
    return app.test_client()


def test_api(pi, client):
    assert client.get("/o").get_json()["data"]["enabled"] is False
    answer = client.post("/o", json={"enabled": True})
    assert answer.status_code == 200 and answer.get_json()["data"]["restart_required"]
    assert pi.cmdline() == on_line(pi)


@pytest.mark.parametrize("body", [{}, {"enabled": "yes"}, [], None])
def test_api_rejects_other_values(pi, client, body):
    assert client.post("/o", json=body).status_code == 400


def test_api_says_why_it_is_not_available(pi, client):
    (pi.path / "overlay-off").unlink()
    answer = client.post("/o", json={"enabled": True})
    assert answer.status_code == 409 and "not supported" in answer.get_json()["message"]
