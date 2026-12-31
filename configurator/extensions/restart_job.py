#!/usr/bin/env python3
"""Install or remove an extension while the RAM overlay is on.

With the overlay on, a package would be gone after the next restart. So the
job is stored in the settings area, the system restarts without the overlay,
the job runs, and the system restarts with the overlay again:

    begin()  -> restart -> resume() runs the job -> restart -> resume() reports

The stored job says at any time what is left to do, so a power cut leads
either to the end of the job or to a job reported as failed, and always back
to the overlay.
"""

import json
import logging
import os
import subprocess
import threading
import time

from .. import overlay
from .jobs import PHASE_FAILED, PHASE_RESTARTING, TERMINAL_PHASES
from .runner import ACTION_UNINSTALL

logger = logging.getLogger(__name__)

JOB_FILE = "/persist/overlay-job.json"
MAX_STARTS = 2              # give up if the job was cut off this often
TIME_LIMIT = 30 * 60
NETWORK_TRIES = 12          # the network may come up after config-server
NETWORK_WAIT = 5
RESTART_DELAY = 3           # lets the web interface fetch the answer


def _restart():
    time.sleep(RESTART_DELAY)
    subprocess.run(["systemctl", "reboot"], check=False)


def _thread(target):
    threading.Thread(target=target, daemon=True).start()


class RestartJob:
    def __init__(self, jobs, runner, path=JOB_FILE, restart=_restart,
                 thread=_thread, sleep=time.sleep):
        self.jobs = jobs
        self.runner = runner
        self.path = path
        self.restart = restart
        self.thread = thread
        self.sleep = sleep
        self._lock = threading.Lock()

    @staticmethod
    def needed():
        """Installing now would not last."""
        return overlay.status()["active"]

    # -- the stored job ---------------------------------------------------

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                stored = json.load(f)
            return stored if stored.get("id") and stored.get("action") else None
        except (OSError, ValueError, AttributeError):
            return None

    def _save(self, stored):
        new = self.path + ".new"
        with open(new, "w", encoding="utf-8") as f:
            json.dump(stored, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(new, self.path)

    # -- before the first restart -------------------------------------------

    def begin(self, package, action, github=None):
        """Store the job and restart without the overlay. Returns the job.

        github: (download_url, sha256) for an extension from GitHub.
        """
        job = self.jobs.create(package, action)
        try:
            self._save({"id": job.id, "package": package, "action": action,
                        "github": github, "phase": PHASE_RESTARTING, "starts": 0})
            overlay.switch_off(maintenance=True)
        except Exception as e:
            job.finish(PHASE_FAILED, error=str(e))
            if os.path.exists(self.path):
                os.unlink(self.path)
            raise
        job.set_phase(PHASE_RESTARTING, 0)
        self.thread(self.restart)
        return job

    # -- at every start of the server ---------------------------------------

    def resume(self):
        """Go on where the last start ended."""
        stored = self._load()
        if stored is None:
            return
        job = self.jobs.restore(stored["id"], stored.get("package"), stored["action"])
        for line in stored.get("log", []):
            job.append_log(line)
        state = overlay.status()

        if stored["phase"] in TERMINAL_PHASES:
            job.finish(stored["phase"], stored.get("exit_code"), stored.get("error"))
            # Cut off between the end of the job and switching back.
            if not stored.get("back") and not state["active"] and not state["enabled"]:
                self._back_to_overlay(stored)
            return
        if state["active"]:
            # The start without the overlay did not happen.
            self._finish(job, stored, PHASE_FAILED, None, "the restart without the RAM overlay failed")
            return
        if stored["starts"] >= MAX_STARTS:
            self._finish(job, stored, PHASE_FAILED, None, "cut off %d times, given up" % MAX_STARTS)
            return
        stored["starts"] += 1
        self._save(stored)
        timer = threading.Timer(TIME_LIMIT, lambda: self._finish(
            job, stored, PHASE_FAILED, None, "not finished after %d minutes" % (TIME_LIMIT // 60)))
        timer.daemon = True
        timer.start()

        def run():
            try:
                self._run(job, stored)
            except Exception as e:
                logger.exception("Extension operation crashed")
                job.finish(PHASE_FAILED, error=str(e))
            timer.cancel()
            result = job.to_dict()
            self._finish(job, stored, result["phase"], result["exit_code"], result["error"])

        self.thread(run)

    def _run(self, job, stored):
        runner, package = self.runner, stored["package"]
        # After a power cut during the first try.
        runner.executor(["/usr/bin/dpkg", "--configure", "-a"], job)
        if stored["action"] == ACTION_UNINSTALL:
            runner.run_uninstall(job, package)
            return
        # The package lists were in RAM.
        for attempt in range(NETWORK_TRIES):
            if attempt:
                self.sleep(NETWORK_WAIT)
            if runner.executor([runner.apt_get, "update", "--error-on=any"], job) == 0:
                break
        if stored.get("github"):
            runner.run_github(job, *stored["github"])
        else:
            runner.run_install(job, package)

    def _finish(self, job, stored, phase, exit_code, error):
        with self._lock:
            if stored["phase"] in TERMINAL_PHASES:
                return      # the time limit and the job ended together
            stored.update(phase=phase, exit_code=exit_code, error=error,
                          log=job.to_dict()["log"][-50:])
            self._save(stored)
        if not job.is_finished:
            job.finish(phase, exit_code, error)
        self._back_to_overlay(stored)

    def _back_to_overlay(self, stored):
        try:
            was_active = overlay.status()["active"]
            overlay.switch_on()
        except Exception as e:
            # Without the overlay is better than a loop of restarts.
            logger.error("Cannot switch the RAM overlay back on: %s", e)
            return
        stored["back"] = True
        self._save(stored)
        if not was_active:
            self.thread(self.restart)
