"""A box for code that nobody has read: a model wrote it, for a question or an exercise. First it is looked at, and only what belongs into
such a piece passes. Then it runs where it can read Python and its libraries and nothing else of this machine, write nowhere but where it is
allowed to, and reach no network. Linux keeps the box (Landlock, seccomp), and a program cannot leave it again.

    python -I box.py [FOLDER] < program.py      runs a program; ends with 3 and a sentence when it may not run
    python -I box.py --look < program.py        only looks at it
    python -I box.py --run FOLDER EXE [ARG]     runs any program, which reads and writes in the folder
"""

import ast
import ctypes
import errno
import os
import struct
import sys

USUAL = set(
    "abc array bisect cmath collections contextlib copy dataclasses datetime decimal enum fractions functools heapq itertools json math"
    " numbers operator pprint random re statistics string textwrap time types typing unicodedata numpy torch pytest solution __future__".split()
)
NEVER = set("open exec eval compile __import__ input breakpoint globals vars locals getattr setattr delattr memoryview exit quit help".split())
OWN = set(
    "__init__ __repr__ __str__ __len__ __eq__ __ne__ __lt__ __le__ __gt__ __ge__ __hash__ __bool__ __iter__ __next__ __getitem__ __setitem__"
    " __delitem__ __contains__ __call__ __add__ __radd__ __iadd__ __sub__ __rsub__ __mul__ __rmul__ __matmul__ __truediv__ __rtruediv__"
    " __floordiv__ __mod__ __pow__ __rpow__ __neg__ __abs__ __enter__ __exit__ __name__ __post_init__ __slots__ __doc__ __class__ __new__"
    " __format__ __reversed__ __index__ __float__ __int__ __setattr__".split()
)
# Ways from numpy and torch to files, other programs and the network.
AWAY = set(
    "save load savez savez_compressed savetxt loadtxt genfromtxt fromfile tofile memmap open_memmap DataSource ctypeslib hub jit onnx"
    " multiprocessing distributed utils f2py distutils system popen spawn fork remove unlink rmtree".split()
)


def look(text, more=()):
    """Why this may not run, or nothing."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError) as e:
        return f"it is no Python: {e}"
    for n in ast.walk(tree):
        names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""] if isinstance(n, ast.ImportFrom) else []
        for name in names:
            if name.split(".")[0] not in USUAL | set(more) or AWAY & set(name.split(".")) or getattr(n, "level", 0):
                return f"it imports {name or 'from beside itself'}"
        if isinstance(n, ast.ImportFrom) and any(a.name in AWAY or a.name == "*" for a in n.names):
            return "it imports what reaches out"
        if isinstance(n, ast.Name) and (n.id in NEVER or n.id.startswith("__") and n.id not in OWN):
            return f"it uses {n.id}"
        if isinstance(n, ast.Attribute) and (n.attr in AWAY or n.attr.startswith("__") and n.attr not in OWN):
            return f"it uses .{n.attr}"
    return None


KEEP = "LANG LANGUAGE LC_ALL LC_CTYPE TZ PYTHONDONTWRITEBYTECODE PYTHONIOENCODING PYTHONUTF8 MPLBACKEND OMP_NUM_THREADS OMP_WAIT_POLICY CHECK_OUT".split()


def forget():
    """The environment can hold keys, and says whose machine this is. Only what a program needs stays, also in the memory where it was
    handed over (/proc/self/environ)."""
    kept = {k: os.environ[k] for k in KEEP if k in os.environ}
    os.environ.clear()
    os.environ.update(kept, PATH="/usr/bin:/bin", HOME="/")
    with open("/proc/self/stat") as f:
        start, end = map(int, f.read().rsplit(")", 1)[1].split()[47:49])  # env_start, env_end
    ctypes.memset(start, 0, end - start)


def mute(libc):
    """No socket of any kind. Landlock stops TCP alone, and that only on newer kernels. But a packet can carry a secret as well, and
    behind a socket in a file sit the session of the reader, or their tmux, and those run whatever they are told."""
    machine, socket = {"x86_64": (0xC000003E, 41), "aarch64": (0xC00000B7, 198)}.get(os.uname().machine, (0, 0))
    if not machine:
        return False
    steps = [
        (0x20, 0, 0, 4),  # for which kind of processor was this call made?
        (0x15, 0, 4, machine),
        (0x20, 0, 0, 0),  # which call is it?
        (0x35, 2, 0, 0x40000000),  # the same calls by other numbers (x32)
        (0x15, 1, 0, socket),
        (0x15, 0, 1, 425),  # io_uring_setup, which could open one by itself
        (0x06, 0, 0, 0x50000 | errno.EACCES),
        (0x06, 0, 0, 0x7FFF0000),
    ]
    code = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *s) for s in steps))
    return libc.prctl(22, 2, struct.pack("HP", len(steps), ctypes.addressof(code)), 0, 0) == 0  # PR_SET_SECCOMP, a filter


READ, WRITE = 0b1101, 0b1_1111_1111_0010  # execute, read a file, list a folder | everything that changes something


def close(write=()):
    """Shuts the box for this process and all that it starts. Says whether there is one: older kernels have none."""
    libc = ctypes.CDLL(None, use_errno=True)
    version = libc.syscall(444, None, 0, 1)  # landlock_create_ruleset, "which version?"
    if version < 1:
        return False
    fs = READ | WRITE | (0x2000 if version >= 2 else 0) | (0x4000 if version >= 3 else 0)
    # Listening and connecting; and signals and hidden sockets to programs outside.
    rules = struct.pack("Q" * (3 if version >= 6 else 2 if version >= 4 else 1), *(fs, 0b11, 0b11)[: 3 if version >= 6 else 2 if version >= 4 else 1])
    box = libc.syscall(444, rules, len(rules), 0)
    if box < 0:
        return False
    here = {p for p in (*sys.path, sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.path.realpath(sys.executable))) if p}
    system = ["/usr", "/lib", "/lib64", "/bin", "/etc/ld.so.cache", "/etc/localtime", "/proc/self", "/proc/meminfo", "/proc/cpuinfo", "/sys/devices/system/cpu"]
    for path, rights in [*((p, READ) for p in (*here, *system)), *((p, fs) for p in ("/dev/null", *write)), ("/dev/urandom", READ)]:
        try:
            fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        except OSError:
            continue
        if not os.path.isdir(path):
            rights &= 0x4007  # a file cannot be listed
        rule = struct.pack("=Qi", rights, fd)
        libc.syscall(445, box, 1, rule, 0)  # landlock_add_rule
        os.close(fd)
    libc.prctl(38, 1, 0, 0, 0)  # PR_SET_NO_NEW_PRIVS
    forget()
    shut = libc.syscall(446, box, 0) == 0  # landlock_restrict_self
    os.close(box)
    return shut and mute(libc)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run"]:
        if not close([os.path.realpath(sys.argv[2])]):
            print("there is no box on this machine", file=sys.stderr)
            sys.exit(3)
        os.execv(sys.argv[3], sys.argv[3:])
    text = sys.stdin.read()
    why = look(text)
    if why:
        print(why, file=sys.stderr)
        sys.exit(3)
    if sys.argv[1:2] == ["--look"]:
        sys.exit(0)
    if not close([os.path.realpath(p) for p in sys.argv[1:]]):
        print("there is no box on this machine", file=sys.stderr)
        sys.exit(3)
    sys.argv = ["program.py"]
    exec(compile(text, "program.py", "exec"), {"__name__": "__main__"})
