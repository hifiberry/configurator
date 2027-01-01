"""The package's install script moves the settings database, once and safely."""

import os
import subprocess
from pathlib import Path

import pytest

from configurator.configdb import ConfigDB

POSTINST = Path(__file__).parent.parent / "debian" / "hifiberry-configurator.postinst"


@pytest.fixture
def root(tmp_path):
    (tmp_path / "var").mkdir()
    return tmp_path


def configure(root):
    subprocess.run(["bash", str(POSTINST), "configure"], check=True,
                   env={**os.environ, "DPKG_ROOT": str(root)})


def old_path(root):
    return str(root / "var/hifiberry/config.sqlite")


def new_path(root):
    return str(root / "var/lib/hifiberry/configurator/config.sqlite")


def test_upgrade_keeps_the_settings_under_both_paths(root):
    ConfigDB(old_path(root)).set("volume", "40")
    configure(root)
    assert (root / "var/hifiberry").is_symlink()
    assert ConfigDB(new_path(root)).get("volume") == "40"
    # What an older version does after a downgrade.
    ConfigDB(old_path(root)).set("volume", "41")
    assert ConfigDB(new_path(root)).get("volume") == "41"


def test_repeating_changes_nothing(root):
    ConfigDB(old_path(root)).set("volume", "40")
    configure(root)
    configure(root)
    assert ConfigDB(old_path(root)).get("volume") == "40"
    assert os.listdir(root / "var/lib/hifiberry/configurator") == ["config.sqlite"]


def test_fresh_install_can_store_settings(root):
    configure(root)
    ConfigDB(old_path(root)).set("volume", "40")
    assert ConfigDB(new_path(root)).get("volume") == "40"


def test_two_databases_leave_the_used_one_alone(root):
    ConfigDB(old_path(root)).set("volume", "40")
    ConfigDB(new_path(root)).set("volume", "90")
    configure(root)
    assert ConfigDB(old_path(root)).get("volume") == "40"
    assert ConfigDB(new_path(root)).get("volume") == "90"
