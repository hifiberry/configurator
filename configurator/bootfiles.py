"""Write files on the boot partition safely.

The boot partition is mounted read-only while the RAM overlay is on. It is
made writable for as long as the write takes.
"""

import logging
import os
import shutil
import subprocess
from contextlib import contextmanager


@contextmanager
def writable(path):
    """Make the file system of path writable, and read-only again after."""
    mount = os.path.dirname(os.path.abspath(path))
    while not os.path.ismount(mount):
        mount = os.path.dirname(mount)
    read_only = os.statvfs(mount).f_flag & os.ST_RDONLY
    # Never the system partition itself.
    if not read_only or mount == "/":
        yield
        return
    subprocess.run(["mount", "-o", "remount,rw", mount], check=True)
    try:
        yield
    finally:
        result = subprocess.run(["mount", "-o", "remount,ro", mount],
                                capture_output=True, text=True)
        if result.returncode:
            logging.warning("%s stays writable: %s", mount, result.stderr.strip())


def write(path, content):
    """Replace path with content. The previous version is kept as .backup.

    At any moment, also after a power cut, path is either the old or the new
    file, never a part of it.
    """
    new = path + ".new"
    with writable(path):
        if os.path.exists(path):
            shutil.copy(path, path + ".backup")
        try:
            with open(new, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(new, path)
        except OSError:
            if os.path.exists(new):
                os.unlink(new)
            raise
        directory = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
