"""The device is announced with the ID from /etc/uuid, so that programs can
recognise it after its address or its host name has changed."""

import configparser
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SERVICES = REPO / "avahi-services"
ID = "755edf13-92a2-4fa5-8295-6495aeb87446"


@pytest.fixture
def root(tmp_path):
    template = tmp_path / "usr/share/hifiberry/avahi/hifiberry.service"
    template.parent.mkdir(parents=True)
    template.write_text((SERVICES / "hifiberry.service").read_text())
    (tmp_path / "etc").mkdir()
    return tmp_path


def announce(root, uuid=None):
    if uuid is not None:
        (root / "etc/uuid").write_text(uuid)
    subprocess.run([str(SERVICES / "announce-device")], check=True,
                   env={**os.environ, "ROOT": str(root)})
    return root / "etc/avahi/services/hifiberry.service"


def txt_records(service_file):
    service = ET.parse(service_file).getroot().find("service")
    assert service.findtext("type") == "_hifiberry._tcp"
    assert service.findtext("port") == "80"
    return [record.text for record in service.findall("txt-record")]


def test_the_id_is_announced(root):
    assert txt_records(announce(root, ID + "\n")) == [f"id={ID}"]


@pytest.mark.parametrize("uuid", [None, "", "\n", "a</txt-record>", "a/b", "a&b"])
def test_without_a_usable_id_the_device_is_still_announced(root, uuid):
    assert txt_records(announce(root, uuid)) == []


def test_a_changed_id_is_taken_over(root):
    announce(root, ID)
    assert txt_records(announce(root, "my-own-id")) == ["id=my-own-id"]


def test_repeating_does_not_touch_the_file(root):
    # Avahi withdraws and repeats the announcement when the file changes.
    service_file = announce(root, ID)
    before = service_file.stat()
    announce(root)
    after = service_file.stat()
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert os.listdir(service_file.parent) == ["hifiberry.service"]


def test_runs_between_the_id_and_avahi():
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read(REPO / "systemd" / "announce-device.service")
    assert "create-uuid.service" in parser["Unit"]["After"].split()
    assert "avahi-daemon.service" in parser["Unit"]["Before"].split()
