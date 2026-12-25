"""What the tests about files share: the reader's program is watched while it changes the disk. Each change can be the last
one before it is killed, and what a power cut could take away can be told from their order. It lies beside every tests.py
while that runs."""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

from serving import HERE, PROGRAM, end_with_us, give_up

STOPPED = 99  # the status of a program that was killed at a change


class Change(NamedTuple):
    what: str  # create, write, truncate, sync, rename or unlink
    path: Path
    to: str  # for rename the new name, for write and truncate a number of bytes

    def __str__(self):
        return f"{self.what} {self.path.name}" + (f" to {Path(self.to).name}" if self.what == "rename" else "")


def _watcher():
    made = HERE / "disk"
    if not made.exists():
        subprocess.run(["gcc", "-O1", "-w", "-o", made, HERE / "disk.c"], check=True, capture_output=True)
    return str(made)


def watched(*args, stop=0, mode="-", within=5, **more):
    """Runs the reader's program and returns how it ended, and the changes it made. `stop`: the number of the change at
    which it is killed: of a write the first half is done, of everything else nothing. `mode`: what goes wrong, one of
    sync, write, rename (each of them fails) and short (each write takes half of the bytes)."""
    with tempfile.TemporaryDirectory() as t:
        log = Path(t) / "log"
        try:
            r = subprocess.run([_watcher(), log, str(stop), mode, *PROGRAM, *map(str, args)], capture_output=True, timeout=within, preexec_fn=end_with_us, **more)
        except subprocess.TimeoutExpired:
            give_up("Your program did not come to an end.")
        lines = [line.split("\t") for line in log.read_text().splitlines()]
        return r, [Change(what, Path(os.path.normpath(path)), os.path.normpath(to) if what == "rename" else to) for what, path, to in lines]


def _works():
    try:
        with tempfile.TemporaryDirectory() as t:
            log = Path(t) / "log"
            r = subprocess.run([_watcher(), log, "0", "-", "/bin/sh", "-c", "echo x > new"], cwd=t, capture_output=True, timeout=5)
            return r.returncode == 0 and [line.split("\t")[0] for line in log.read_text().splitlines()] == ["create", "write"]
    except (OSError, subprocess.SubprocessError):
        return False


# Not every system lets one program watch another. Tests that need it are only there when it works: `if CAN_WATCH:`.
CAN_WATCH = _works()


def power_cut(changes):
    """What could be missing after a power cut that comes behind these changes, as a sentence, or nothing. The content of a
    file is safe after a sync of the file, and its name after a sync of the directory."""
    content, names = {}, {}
    for c in changes:
        if c.what in ("write", "truncate"):
            content[c.path] = c
        elif c.what == "create":
            names[c.path.parent] = c
        elif c.what == "sync":
            content.pop(c.path, None)
            names.pop(c.path, None)
        elif c.what == "rename":
            if c.path in content:
                return f"{c.path.name} got the name {Path(c.to).name} before its content was on the disk: no fsync came between."
            names[Path(c.to).parent] = c
        elif c.what == "unlink":
            content.pop(c.path, None)
    for path in content:
        return f"What was written to {path.name} is not on the disk yet: no fsync came after the last write."
    for c in names.values():
        return f"The new name {Path(c.to if c.what == 'rename' else c.path).name} is not on the disk yet: no fsync of the directory came after it."
    return None
