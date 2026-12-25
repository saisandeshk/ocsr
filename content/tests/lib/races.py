"""What the tests about threads share: ThreadSanitizer sees two threads that use the same memory with no order between
them, also when it went well this time. It can miss a single access: a test should repeat what may race, and use what it
reads. It lies beside every tests.py while that runs."""

import ctypes
import os
import pathlib
import re
import subprocess
import tempfile

import pytest

SOURCE = pathlib.Path(os.environ["SOURCE"])
CPP, C = "g++ -std=gnu++23", "gcc -std=gnu17"
YOURS = f'#define main your_main\n#include "{SOURCE}"\n#undef main\n'
THREADS = "#include <thread>\nint main() { std::thread([] {}).join(); }\n"


def _build(folder, code, sources, compiler):
    code_at = pathlib.Path(folder) / ("test.cpp" if compiler == CPP else "test.c")
    code_at.write_text(code)
    return subprocess.run(
        [*compiler.split(), "-g", "-O1", "-w", "-fsanitize=thread", "-I", SOURCE.parent, "-o", "test", code_at, *sources, "-pthread"],
        cwd=folder,
        capture_output=True,
        text=True,
    )


def _in_place():
    """Its memory where it always is. ThreadSanitizer needs certain addresses; where the kernel scatters memory widely, it finds
    them taken now and then, and turns in a circle."""
    ctypes.CDLL(None).personality(0x0040000)


def _run(folder, *args, **more):
    env = {**os.environ, "TSAN_OPTIONS": "halt_on_error=1 exitcode=66"}
    # Threads that hand something to and fro wait for their turn each time, and on a machine with much to do that is long.
    long = 60 if os.getloadavg()[0] > (os.cpu_count() or 1) else 10
    return subprocess.run([pathlib.Path(folder) / "test", *args], cwd=folder, env=env, capture_output=True, text=True, timeout=long, preexec_fn=_in_place, **more)


def _works():
    try:
        with tempfile.TemporaryDirectory() as t:
            return _build(t, THREADS, [], CPP).returncode == 0 and _run(t).returncode == 0
    except OSError:
        return False


# Not every system has it. Tests that need it are only there when it works: `if HAS_TSAN:`.
HAS_TSAN = _works()


def _sentence(report):
    """What the report says about the reader's own lines."""
    accesses = re.split(r"\n  (?=(?:Previous )?(?:atomic )?(?:read|write) of size)", report, flags=re.I)[1:3]
    said = []
    for a in accesses:
        kind = "write" if re.search(r"write of size", a[:60], re.I) else "read"
        line = next((f"{pathlib.Path(p).name}:{n}" for p, n in re.findall(r"#\d+ .*? (/[^\s:]+):(\d+)", a) if pathlib.Path(p).parent == SOURCE.parent), None)
        said.append(f"a {kind} in {line}" if line else f"a {kind}")
    if "data race" in report and len(said) == 2:
        return f"Two threads use the same memory with no order between them: {said[0]} and {said[1]}. ThreadSanitizer found it."
    found = re.search(r"SUMMARY: ThreadSanitizer: (.*)", report)
    return f"ThreadSanitizer found this: {found[1]}" if found else report[-600:]


def race_free(folder, code, *sources, compiler=CPP, args=(), **more):
    """Builds this program with ThreadSanitizer, runs it and returns what it printed."""
    b = _build(folder, code, sources, compiler)
    if b.returncode:
        pytest.fail(b.stderr[:1500], pytrace=False)
    try:
        r = _run(folder, *args, **more)
    except subprocess.TimeoutExpired:
        pytest.fail("The threads did not come to an end.", pytrace=False)
    if "ThreadSanitizer" in r.stderr or r.returncode == 66:
        pytest.fail(_sentence(r.stderr), pytrace=False)
    return r
