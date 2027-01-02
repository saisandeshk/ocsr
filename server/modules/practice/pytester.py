"""Runs tests in no time: this process keeps pytest and numpy loaded and forks for every request.

One JSON line in, {"id", "dir", "files", "limit"}; JSON lines out, {"id", "test": {...}} for each test and {"id", "done": ...} at the end.
For a test that fails it says what was called, with what, what came back, and what was expected, without anyone reading a traceback.
"""
import ast, contextlib, ctypes, functools, inspect, io, itertools, json, os, re, resource, select, shlex, signal, sys, time, traceback, types

sys.path[:0] = [(here := os.path.dirname(os.path.abspath(__file__))), os.path.join(here, "../../../native/along")]; import box, ocsr_shapes; del sys.path[:2]  # noqa: E401,E402,E702 — before any folder of the reader's is looked at

out = os.fdopen(os.dup(1), "w", buffering=1); os.dup2(2, 1)
try:
    import numpy as np
    np.set_printoptions(precision=6, suppress=True, threshold=60, edgeitems=4, linewidth=96)
except ImportError:
    np = None
try:
    import pytest
except ImportError:
    out.write(json.dumps({"missing": "pytest"}) + "\n"); sys.exit(3)
import _pytest.assertion.rewrite, _pytest.python, _pytest.fixtures, _pytest.capture, _pytest.tmpdir, _pytest.monkeypatch  # noqa: E401,F401

MOST = 1500
STORY = 8000  # what a test says itself: one of a cluster tells what happened, event by event
# What the tests of a problem are run with. A mistake is never in there, and nobody wants to be led there.
HARNESS = ("cases_runtime.py", "sql_runtime.py", "_load.py")


def show(v):
    """A value the way a person would write it down."""
    # A text of a kind of its own is still a text. A list that counts how often it is read must not be read by us.
    if isinstance(v, str) and type(v) is not str: v = str.__str__(v)
    if isinstance(v, (list, dict, tuple, set, str, int, float)) and type(v).__module__ not in ("builtins", "collections", "numpy"): return f"<{type(v).__name__}>"
    try:
        if np is not None and isinstance(v, np.ndarray):
            s = np.array2string(v, separator=", ", threshold=60, edgeitems=4); s += "" if v.dtype.kind in "fib" and v.ndim == 1 else f"   {v.dtype}, shape {v.shape}"
        elif np is not None and isinstance(v, np.generic): s = repr(v.item())
        elif arrays(v): s = several(v, show)
        elif isinstance(v, (list, tuple)) and np is not None and any(isinstance(x, np.generic) for x in v): s = ("[%s]" if isinstance(v, list) else "(%s)") % ", ".join(show(x) for x in v)
        elif type(v).__name__ == "Tensor": s = repr(v)
        elif type(v).__name__ in ("ApproxScalar", "ApproxSequenceLike", "ApproxNumpy", "ApproxMapping"): s = "about " + show(v.expected)
        else: s = repr(v)
    except Exception as e:
        s = f"<{type(v).__name__}: {e}>"
    return s if len(s) <= MOST else s[:MOST] + " …"


def arrays(v):
    """Whether it is a list, a tuple or a dict with arrays in it, such as the weights of a network."""
    if type(v) not in (list, tuple, dict): return False
    return any(type(x).__name__ in ("ndarray", "Tensor") or arrays(x) for x in (v.values() if type(v) is dict else v))


def several(v, one):
    """Each array in a line of its own, or all in one line where there is room for them."""
    a, b = {list: "[]", tuple: "()", dict: "{}"}[type(v)]
    parts = [f"{k!r}: {one(x)}" for k, x in list(v.items())[:12]] if type(v) is dict else [one(x) for x in v[:12]]
    line = a + ", ".join(parts) + ("," if type(v) is tuple and len(v) == 1 else "") + b
    if len(line) <= 72 and "\n" not in line and len(v) <= 12: return line
    return "\n".join([a, *("  " + under(p, 2) + "," for p in parts), *([f"  … and {len(v) - 12} more"] if len(v) > 12 else []), b])


def under(s, by):
    """The rows of an array stand under each other, and what is listed one step further in."""
    first = s.split("\n")[0]; begins = re.search(r"tensor\(|\[", first) if first[-1:] not in ("[", "(", "{") else None
    return s.replace("\n", "\n" + " " * (by + (begins.start() if begins else 0)))


def pythonic(s):
    """What a checker has written as JSON, as Python writes it: null is None here."""
    try: return repr(json.loads(s))
    except ValueError: pass
    # It was too long, and ends in the middle. The other side is whole, and the two are held against each other word by word.
    words = {"null": "None", "true": "True", "false": "False"}
    one = lambda t: words.get(t) or (repr(json.loads(t)) if len(t) > 1 and t[-1] == '"' else "'" + t[1:])
    return re.sub(r'"(?:[^"\\]|\\.)*"?|\b(?:null|true|false)\b', lambda m: one(m[0]), s)


def brief(v):
    """An argument: a small array in one line, as one would type it. Of a larger one the shape is worth knowing."""
    if arrays(v): return several(v, brief)[:MOST]
    s = show(v)
    if np is None or not isinstance(v, np.ndarray) or v.size > 60: return s
    line = re.sub(r"\s*\n\s*", " ", np.array2string(v, separator=", ", threshold=60, max_line_width=10**6)) + ("" if v.dtype.kind in "fib" else f"   {v.dtype}")
    return line if len(line) <= 72 else s


def called(f, a, k):
    """f(a, b): in one line where there is room for it, and otherwise each argument in a line of its own, with its name."""
    try: names = [p.name for p in inspect.signature(f).parameters.values() if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
    except (TypeError, ValueError): names = []
    given = [brief(x) for x in a]; more = [f"{n}={brief(x)}" for n, x in k.items()]; line = f"{f.__name__}({', '.join(given + more)})"
    if len(line) <= 76 and "\n" not in line: return line
    rows = [f"{names[i]}={s}" if i < len(names) else s for i, s in enumerate(given)] + more
    return f"{f.__name__}(\n" + ",\n".join("  " + under(r, 2) for r in rows) + "\n)"


def spoken(name):
    """test_01_mean_of_two -> Mean of two."""
    base, _, case = name.partition("["); case = case.rstrip("]"); base = re.sub(r"^test_?(\d+_)?", "", base).replace("_", " ").strip()
    if case and base in ("case", ""): base, case = re.sub(r"[_-]", " ", case), ""
    return (base[:1].upper() + base[1:] or name) + (f": {case}" if case else "")


class Watch:
    def __init__(self, send, folder, own, top, given=()): self.given = set(given); self.send, self.folder, self.own, self.top, self.compared, self.calls, self.began, self.cause, self.made, self.failed, self.told = send, folder, own, top, None, [], 0, None, [], False, False

    # What the solution was asked, and what it said. The tests see the module itself through this, with its variables as they are
    # now, and may replace things in it; the solution's own calls to itself are not watched.
    def watched(self, module):
        own = types.ModuleType.__dict__["__dict__"].__get__
        class View(types.ModuleType):
            def __getattr__(v, k): return getattr(module, k)
            def __setattr__(v, k, x): setattr(module, k, x); own(v).pop(k, None)
            def __delattr__(v, k): own(v).pop(k, None); hasattr(module, k) and delattr(module, k)
            def __dir__(v): return dir(module)
            # monkeypatch looks here for what it puts back after the test, and deletes what it does not find.
            __dict__ = property(lambda v: {**vars(module), **own(v)})
        view = View(module.__name__)
        for k, f in list(vars(module).items()):
            if isinstance(f, types.FunctionType) and f.__module__ == module.__name__ and not k.startswith("_") and not inspect.isgeneratorfunction(f) and not inspect.iscoroutinefunction(f): own(view)[k] = self.wrap(f)
            elif k.startswith("__"): own(view)[k] = f
        return view

    def wrap(self, f):
        @functools.wraps(f)
        def g(*a, **k):
            if len(self.calls) > 400: return f(*a, **k)
            me = [called(f, a, k), None]; self.calls.append(me)
            r = f(*a, **k); me[1] = show(r); return r
        return g

    def pytest_collection_finish(self, session): self.told = True; self.send({"count": len(session.items)})
    def pytest_runtest_logstart(self, nodeid):
        self.compared, self.calls = None, []
        if (kit := sys.modules.get("kit")) and hasattr(kit, "last"): kit.last = {}
        if not self.failed: ocsr_shapes.anew()

    # What the lines of the solution made: in the first test that fails, which is the one that is looked at, or in the last.
    def pytest_runtest_logfinish(self, nodeid):
        if not self.failed: self.made = [m for m in ocsr_shapes.out if os.path.basename(m["f"]) in self.own] or self.made
    def pytest_assertrepr_compare(self, op, left, right): self.compared = (op, show(left), show(right))

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self, item, call):
        r = (yield).get_result()
        if r.when == "call" or r.failed or r.skipped:
            t = {"name": spoken(item.name), "id": item.nodeid, "ok": None if r.skipped else not r.failed, "ms": round(call.duration * 1000, 2)}
            if r.failed: t.update(self.why(call.excinfo, item)); self.pytest_runtest_logfinish(None); self.failed = True
            # Type and shape are worth a word only where the two differ in them.
            kinds = [re.search(r"   \w+, shape \([\d, ]*\)$", str(t.get(k) or "")) for k in ("got", "want")]
            if all(kinds) and kinds[0][0] == kinds[1][0] and "..." not in t["got"]: t["got"], t["want"] = (t[k][:m.start()] for k, m in zip(("got", "want"), kinds))
            elif r.skipped: t["message"] = str(r.longrepr[2] if isinstance(r.longrepr, tuple) else "").replace("Skipped: ", "")
            text = "".join(c for n, c in r.sections if n.startswith("Captured std"))
            if text: t["out"] = text[-4000:]
            self.send({"test": t})

    # A file that cannot be loaded: what Python said about it, without the way pytest got there.
    def pytest_exception_interact(self, call, report):
        if not isinstance(report, pytest.CollectReport): return
        e = call.excinfo.value; e = e.__cause__ if isinstance(e, pytest.Collector.CollectError) and e.__cause__ else e
        self.cause = "".join(traceback.format_exception(e, chain=False))

    def pytest_collectreport(self, report):
        if report.failed: self.send({"broken": self.tidy(str(report.longreprtext if hasattr(report, "longreprtext") else report.longrepr)), "cause": self.cause}); self.cause = None

    def tidy(self, s): return s.replace(self.folder + "/", "")[-6000:]

    def why(self, info, item):
        e, tb, frames = info.value, info.tb, []
        while tb: frames.append((tb.tb_frame, tb.tb_lineno)); tb = tb.tb_next
        here = [(f, n) for f, n in frames if (p := f.f_code.co_filename).startswith(self.top + "/") and "/site-packages/" not in p and os.path.basename(p) not in HARNESS and p not in self.given]; t = {}
        # What lies in another folder of the project is what the tests are about.
        own = lambda f: not f.f_code.co_filename.startswith(self.folder + "/") or os.path.basename(f.f_code.co_filename) in self.own
        test = next(((f, n) for f, n in reversed(here) if not own(f)), None); mine = next(((f, n) for f, n in reversed(here) if own(f)), None)
        if test: t["at"] = {"path": os.path.relpath(test[0].f_code.co_filename, self.folder), "line": test[1]}
        if mine: t["own"] = {"path": os.path.relpath(mine[0].f_code.co_filename, self.folder), "line": mine[1]}
        elif test and (f := self.asked(test[0], test[1], own)): t["from"] = {"path": os.path.relpath(f.co_filename, self.folder), "line": f.co_firstlineno}
        if self.calls: t["call"], t["returned"] = self.calls[-1][0], self.calls[-1][1]
        # The kit of the labs in C starts the reader's program itself, and knows what it gave it.
        given = getattr(sys.modules.get("kit"), "last", None) or {}; t.update({k: str(given[k])[:4000] for k in ("args", "stdin", "call", "returned") if given.get(k)})
        if self.compared and isinstance(e, AssertionError): t["op"], t["got"], t["want"] = self.compared
        elif isinstance(e, AssertionError):
            # numpy's own checks know both sides; "assert np.isclose(f(x), y)" has them in the source.
            for f, _ in reversed(frames):
                l = f.f_locals
                if "actual" in l and ("desired" in l or "expected" in l) and "numpy" in f.f_code.co_filename: t["op"], t["got"], t["want"] = "is close to" if "rtol" in l or "atol" in l else "equals", show(l["actual"]), show(l.get("desired", l.get("expected"))); break
            else:
                if test: t.update(self.sides(*test))
        if not isinstance(e, AssertionError):
            t["error"] = type(e).__name__; t["message"] = str(e)[:STORY]
            if type(e).__name__ == "Failed": del t["error"]
        elif (m := re.match(r"Wrong answer\.\s*\nInput: .*?\nExpected: (.*?)\nGot: (.*)\Z", str(e), re.S)): t["op"], t["want"], t["got"] = "==", pythonic(m[1])[:MOST], pythonic(m[2])[:MOST]
        elif str(e) and not ("got" in t and str(e).startswith(("assert", "\n", "Arrays are not", "Not equal"))):
            m = str(e).split("\n"); t["message"] = "\n".join(x for x in m if not re.match(r"^(assert |\s*\+\s+where|\s+\+)", x))[:STORY].strip()
        return t

    def asked(self, frame, line, own):
        """Of the reader's functions the one that a test has used last, up to the line where it failed: its answer is what is wrong."""
        try:
            tree = ast.parse(open(frame.f_code.co_filename).read()); names = {**frame.f_globals, **frame.f_locals}
            test = max((n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= line <= n.end_lineno), key=lambda n: n.lineno)
            used = sorted((n for n in ast.walk(test) if isinstance(n, (ast.Name, ast.Attribute)) and n.lineno <= line), key=lambda n: (n.lineno, n.col_offset), reverse=True)
            # `solve`, or `mine.solve` where `mine` is a module, a class or an object of one.
            used = [names.get(n.id) if isinstance(n, ast.Name) else getattr(names.get(n.value.id), n.attr, None) if isinstance(n.value, ast.Name) else None for n in used]

            def mine(f):
                for g in (getattr(f, "__init__", None), *vars(f).values()) if inspect.isclass(f) else (f,):
                    g = inspect.unwrap(g) if callable(g) else None; code = getattr(getattr(g, "__func__", g), "__code__", None)
                    if code and code.co_filename.startswith(self.top + "/") and code.co_filename not in self.given and "/site-packages/" not in code.co_filename and own(types.SimpleNamespace(f_code=code)): return code
            # A test that only uses a helper of its own holds an object of the reader's, or the helper knows what it asks.
            behind = (f.__globals__.get(x) for f in used if inspect.isfunction(f) for x in reversed(f.__code__.co_names))
            return next(filter(None, map(mine, itertools.chain(used, map(type, used), behind))), None)
        except Exception: return None  # noqa: BLE001

    def sides(self, frame, line):
        try:
            tree = ast.parse(open(frame.f_code.co_filename).read()); a = next(n for n in ast.walk(tree) if isinstance(n, ast.Assert) and n.lineno <= line <= (n.end_lineno or n.lineno)); c = a.test
            if isinstance(c, ast.Call) and getattr(c.func, "attr", getattr(c.func, "id", "")) in ("isclose", "allclose", "array_equal", "array_equiv") and len(c.args) >= 2:
                before = list(self.calls); g, w = (eval(compile(ast.Expression(x), "", "eval"), frame.f_globals, frame.f_locals) for x in c.args[:2]); self.calls = before
                return {"op": "is close to" if "close" in getattr(c.func, "attr", getattr(c.func, "id", "")) else "equals", "got": show(g), "want": show(w)}
            return {"asserted": ast.unparse(c)[:600]}
        except Exception: return {}


def work(q, w):
    pipe = os.fdopen(w, "w", buffering=1); send = lambda m: pipe.write(json.dumps({"id": q["id"], **m}, default=str) + "\n"); folder = os.path.realpath(q["dir"])
    # A limit of 1 byte turns crash reports off: a program that crashes in a test leaves nothing behind, and takes no second to write it.
    os.setpgid(0, 0); resource.setrlimit(resource.RLIMIT_CORE, (1, resource.getrlimit(resource.RLIMIT_CORE)[1])); os.chdir(q.get("cwd") or folder); sys.path[:0] = [folder, *map(os.path.realpath, q["above"])]; null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2): os.dup2(null, fd)
    sys.stdout, sys.stderr, sys.stdin = io.TextIOWrapper(os.fdopen(1, "wb", 0), write_through=True), io.TextIOWrapper(os.fdopen(2, "wb", 0), write_through=True), open(0)
    sys.dont_write_bytecode = True; os.environ.update(q.get("env") or {}); watch = Watch(send, folder, set(q.get("own") or ["solution.py"]), os.path.realpath(q["top"]), map(os.path.realpath, q.get("given") or []))
    ocsr_shapes.begin([], folder)
    if q.get("boxed") and not box.close([folder]): send({"broken": "Linux on this machine cannot shut these tests in, so they were not run."}); send({"done": 0}); pipe.close(); os._exit(0)
    if os.path.exists("_load.py"):
        import _load; plain = _load.load_solution

        def load(ref):
            m = plain(ref); return watch.watched(m) if m.__name__ == "solution" else m
        _load.load_solution = load
    # Only what lies here is prepared by pytest. With a plain *.py that would be every module of every library, and torch has thousands.
    ours = f"python_files={shlex.quote(folder)}/*.py"
    t = time.time(); loud = io.StringIO()
    # What stops pytest before it has looked at a test, such as a conftest.py that cannot be loaded, it only prints.
    with contextlib.redirect_stderr(loud): code = pytest.main(["-p", "no:cacheprovider", "-p", "no:terminal", "--rootdir", folder, "--confcutdir", q["top"], "-c", os.devnull, "--override-ini", ours, *(os.path.join(folder, f) for f in q["files"])], plugins=[watch])
    if code == 4 and not watch.told: send({"broken": watch.tidy(loud.getvalue()), "cause": "\n".join(l[4:] for l in loud.getvalue().split("\n") if l.startswith("E   "))})
    send({"shapes": watch.made}); send({"done": int(code), "ms": round((time.time() - t) * 1000, 1)}); pipe.close()
    while True: signal.pause()  # it is ended from outside, together with what its tests have started and not ended


running = {}
PAGE = os.sysconf("SC_PAGE_SIZE")


def tree(pid):
    """A process, all that it has started, and what those have."""
    every = [pid]
    for p in every:
        try:
            for t in os.listdir(f"/proc/{p}/task"):
                with open(f"/proc/{p}/task/{t}/children") as f: every += map(int, f.read().split())
        except (OSError, ValueError): pass  # it has just ended, or this is no Linux
    return every


def memory(pid, exactly=False):
    """The kilobytes that a process holds with all that it has started. What they share is counted once if it has to be exact."""
    kb = 0
    for p in tree(pid):
        try:
            if exactly:
                with open(f"/proc/{p}/smaps_rollup") as f: kb += sum(int(l.split()[1]) for l in f if l.startswith("Pss:"))
            else:
                with open(f"/proc/{p}/statm") as f: kb += int(f.read().split()[1]) * PAGE >> 10
        except (OSError, ValueError): pass
    return kb


def full(x):
    """Whether it takes more than it may. Looked at four times a second: the fastest fill a few gigabytes in that time."""
    if not x["most"] or time.time() < x["look"]: return False
    x["look"] = time.time() + 0.25; return memory(x["pid"]) > x["most"] and memory(x["pid"], True) > x["most"]


def main():
    """Requests come on standard input; every one gets a child of its own, and nothing outlives this process."""
    signal.signal(signal.SIGCHLD, lambda *_: None); buffer = b""; out.write(json.dumps({"ready": sys.version.split()[0]}) + "\n")
    while True:
        fds = [0, *running]; ready, _, _ = select.select(fds, [], [], 0.25 if running else 600)
        if not ready and not running: return
        for fd in ready:
            if fd == 0:
                d = os.read(0, 1 << 16)
                if not d:
                    for x in running.values(): kill(x)
                    return
                buffer += d
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1); q = json.loads(line)
                    if q.get("stop"):
                        for x in running.values():
                            if x["id"] == q["stop"]: kill(x)
                        continue
                    r, w = os.pipe(); here = os.getpid(); pid = os.fork()
                    if not pid:
                        os.close(r)
                        # However this process ends, the test ends with it: PR_SET_PDEATHSIG.
                        try: ctypes.CDLL(None).prctl(1, signal.SIGKILL)
                        except (OSError, AttributeError): pass
                        if os.getppid() != here: os._exit(1)
                        try: work(q, w)
                        except BaseException as e:  # noqa: BLE001
                            try: os.write(w, (json.dumps({"id": q["id"], "broken": f"{type(e).__name__}: {e}"}) + "\n").encode())
                            finally: os._exit(1)
                    os.close(w); running[r] = {"id": q["id"], "pid": pid, "until": time.time() + q.get("limit", 60), "said": False, "late": False, "most": q.get("most"), "full": False, "look": 0}
            else:
                x = running[fd]; d = os.read(fd, 1 << 16)
                if d:
                    x["rest"] = x.get("rest", b"") + d; *lines, x["rest"] = x["rest"].split(b"\n")
                    for l in lines:
                        # A server that is left would hold its port at the next check.
                        if b'"done"' in l and "done" in json.loads(l): x["said"] = True; kill(x)
                        out.write(l.decode() + "\n")
                else:
                    os.close(fd); del running[fd]; _, st = os.waitpid(x["pid"], 0)
                    if not x["said"]: out.write(json.dumps({"id": x["id"], "done": -1, "signal": os.WTERMSIG(st) if os.WIFSIGNALED(st) else 0, "late": x["late"], "full": x["full"]}) + "\n")
        for x in running.values():
            if time.time() > x["until"] and not x["late"]: x["late"] = True; kill(x)
            elif not x["full"] and full(x): x["full"] = True; kill(x)


def kill(x):
    """Ends a test with all that it has started, also what has a session of its own, which a signal to the group does not reach."""
    every = tree(x["pid"])
    for f, p in ((os.killpg, x["pid"]), *((os.kill, p) for p in every)):
        try: f(p, signal.SIGKILL)
        except OSError: pass


main()
