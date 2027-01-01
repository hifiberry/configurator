"""Installing an extension with the RAM overlay on: two restarts, one job."""

import json
import types

import pytest

from configurator.extensions import restart_job
from configurator.extensions.jobs import JobRegistry
from configurator.extensions.restart_job import RestartJob
from configurator.extensions.runner import ExtensionRunner


class Device:
    """What survives a restart, and what the overlay does."""

    def __init__(self, path):
        self.path = str(path / "job.json")
        self.active = self.enabled = True
        self.restarts = 0
        self.commands = []
        self.update_fails = 0
        self.install_code = 0
        self.known = {"hifiberry-x"}
        self.power_cut = None       # the command that never ends

    def status(self):
        return {"active": self.active, "enabled": self.enabled}

    def switch_off(self, maintenance=False):
        assert maintenance
        self.enabled = False

    def switch_on(self):
        self.enabled = True

    def execute(self, argv, job):
        self.commands.append(argv[1])
        if argv[1] == self.power_cut:
            raise PowerCut
        if argv[1] == "update" and self.update_fails:
            self.update_fails -= 1
            return 100
        return self.install_code if argv[-1].startswith("hifiberry") else 0

    def start(self):
        """Start config-server; returns its (registry, restart job)."""
        jobs = JobRegistry()
        catalog = types.SimpleNamespace(
            get_extension=lambda p: p if p in self.known else None)
        runner = ExtensionRunner(catalog, jobs, executor=self.execute, refresher=lambda: None)
        job = RestartJob(jobs, runner, path=self.path, thread=lambda f: f(),
                         sleep=lambda s: None, restart=self._restart)
        try:
            job.resume()
        except PowerCut:
            pass
        return jobs, job

    def _restart(self):
        self.restarts += 1

    def reboot(self):
        self.active = self.enabled
        return self.start()

    def stored(self):
        with open(self.path) as f:
            return json.load(f)


class PowerCut(BaseException):
    pass


@pytest.fixture
def device(tmp_path, monkeypatch):
    device = Device(tmp_path)
    monkeypatch.setattr(restart_job, "overlay", device)
    return device


def test_install_restarts_twice_and_reports_under_the_same_id(device):
    _, job = device.start()
    begun = job.begin("hifiberry-x", "install")
    assert begun.phase == "restarting" and device.restarts == 1 and not device.enabled
    assert device.commands == []

    jobs, _ = device.reboot()
    assert device.commands == ["--configure", "update", "-y"]
    assert jobs.get(begun.id).phase == "done"
    assert device.enabled and device.restarts == 2

    jobs, _ = device.reboot()
    assert jobs.get(begun.id).phase == "done" and jobs.active_job is None
    assert device.active and device.restarts == 2 and len(device.commands) == 3


def test_uninstall_needs_no_network(device):
    device.start()[1].begin("hifiberry-x", "uninstall")
    device.reboot()
    assert device.commands == ["--configure", "-y"] and device.enabled


def test_waits_for_the_network(device):
    device.update_fails = 3
    device.start()[1].begin("hifiberry-x", "install")
    device.reboot()
    assert device.commands.count("update") == 4 and device.stored()["phase"] == "done"


def test_failed_install_is_reported_and_the_overlay_comes_back(device):
    device.install_code = 100
    begun = device.start()[1].begin("hifiberry-x", "install")
    device.reboot()
    jobs, _ = device.reboot()
    job = jobs.get(begun.id)
    assert job.phase == "failed" and job.exit_code == 100 and "100" in job.error
    assert device.active


def test_power_cut_during_the_install_is_repeated_once(device):
    begun = device.start()[1].begin("hifiberry-x", "install")
    device.power_cut = "-y"
    device.reboot()
    assert not device.enabled
    device.power_cut = None
    jobs, _ = device.reboot()
    assert jobs.get(begun.id).phase == "done" and device.enabled


def test_gives_up_after_two_cut_off_starts(device):
    begun = device.start()[1].begin("hifiberry-x", "install")
    device.power_cut = "-y"
    device.reboot()
    device.reboot()
    ran = len(device.commands)
    jobs, _ = device.reboot()
    assert "given up" in jobs.get(begun.id).error
    assert len(device.commands) == ran and device.enabled


def test_power_cut_before_switching_back(device, monkeypatch):
    device.start()[1].begin("hifiberry-x", "install")
    monkeypatch.setattr(device, "switch_on", lambda: (_ for _ in ()).throw(PowerCut()))
    device.reboot()
    assert device.stored()["phase"] == "done" and not device.enabled
    monkeypatch.undo()
    monkeypatch.setattr(restart_job, "overlay", device)
    device.reboot()
    assert device.enabled and device.commands.count("-y") == 1


def test_start_without_overlay_that_did_not_happen(device):
    begun = device.start()[1].begin("hifiberry-x", "install")
    jobs, _ = device.start()        # still with the overlay
    assert jobs.get(begun.id).phase == "failed"
    assert device.commands == [] and device.enabled and device.restarts == 1


def test_overlay_that_cannot_come_back_does_not_restart_forever(device, monkeypatch):
    device.start()[1].begin("hifiberry-x", "install")
    monkeypatch.setattr(device, "switch_on",
                        lambda: (_ for _ in ()).throw(RuntimeError("no settings area")))
    device.reboot()
    device.reboot()
    assert device.restarts == 1


def test_stored_job_passes_the_gate_again(device):
    begun = device.start()[1].begin("hifiberry-x", "install")
    device.known.clear()
    jobs, _ = device.reboot()
    assert jobs.get(begun.id).phase == "failed" and "-y" not in device.commands


@pytest.mark.parametrize("content", ["", "{", "[]", "{}", '"x"'])
def test_damaged_job_file_is_ignored(device, content):
    with open(device.path, "w") as f:
        f.write(content)
    device.start()
    assert device.restarts == 0 and device.commands == []


def test_no_restart_if_the_overlay_cannot_be_switched(device, monkeypatch):
    monkeypatch.setattr(device, "switch_off",
                        lambda maintenance: (_ for _ in ()).throw(OSError("read-only")))
    jobs, job = device.start()
    with pytest.raises(OSError):
        job.begin("hifiberry-x", "install")
    assert device.restarts == 0 and jobs.active_job is None
    device.start()
    assert device.commands == []


# -- API ---------------------------------------------------------------------

@pytest.fixture
def client(device, monkeypatch):
    flask = pytest.importorskip("flask")
    from configurator.handlers import extensions_handler
    monkeypatch.setattr(extensions_handler, "jsonify", flask.jsonify)
    monkeypatch.setattr(extensions_handler, "request", flask.request)
    jobs, job = device.start()
    empty = types.SimpleNamespace(get_extension=lambda p: None)
    handler = extensions_handler.ExtensionsHandler(
        catalog=empty, github_catalog=empty, sources=empty, github_sources=empty,
        jobs=jobs, runner=job.runner, restart_job=job)
    app = flask.Flask(__name__)
    app.add_url_rule("/<package>", "i", handler.handle_install, methods=["POST"])
    app.add_url_rule("/<package>", "u", handler.handle_uninstall, methods=["DELETE"])
    return app.test_client()


@pytest.mark.parametrize("method", ["post", "delete"])
def test_api_asks_before_restarting(device, client, method):
    for body in (None, {}, {"allow_restart": "yes"}):
        answer = getattr(client, method)("/hifiberry-x", json=body)
        assert answer.status_code == 409 and answer.get_json()["code"] == "restart_required"
    assert device.restarts == 0 and device.enabled


def test_api_starts_the_job(device, client):
    answer = client.post("/hifiberry-x", json={"allow_restart": True})
    assert answer.status_code == 202
    assert answer.get_json()["data"]["job"]["phase"] == "restarting" and device.restarts == 1


def test_api_refuses_other_packages_before_restarting(device, client):
    assert client.post("/bash", json={"allow_restart": True}).status_code == 403
    assert device.restarts == 0


def test_api_without_overlay_installs_at_once(device, client):
    device.active = device.enabled = False
    assert client.post("/hifiberry-x").status_code == 202
    assert device.restarts == 0
