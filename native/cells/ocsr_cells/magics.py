# What people write in cells that is not Python. The desk turns `!ls` into __cells__.shell("ls") and `%cd x` into
# __cells__.magic("cd", "x") (shared/cells.ts, translate); here they do what they say.
import ast
import contextlib
import difflib
import fcntl
import importlib
import io
import os
import pty
import re
import select
import shlex
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time

from .wrong import Say

COLS = 100
# What pip is told and uv does not know: it asks nothing, and keeps nothing where pip would.
NOT_UV = ("-y", "--yes", "--user", "-qq", "--no-cache-dir", "--root-user-action=ignore")
# Nobody builds these for a notebook: it takes a Fortran compiler and half an hour. A version that was never made for this
# Python is as good as none.
LARGE = ("numpy", "scipy", "pandas", "matplotlib", "scikit-learn")
# What a package needs and only says in its manual, because Colab has it already.
SILENT = {"d2l": ("torch", "torchvision")}


def spent(s):
    """A time the way people say it."""
    if s >= 60:
        m, s = divmod(round(s), 60)
        h, m = divmod(m, 60)
        return f"{h} h {m} min" if h else f"{m} min {s} s"
    for size, unit in ((1, "s"), (1e-3, "ms"), (1e-6, "µs")):
        if s >= size:
            return f"{s / size:.3g} {unit}"
    return f"{s / 1e-9:.3g} ns"


class Lines(list):
    """What `files = !ls` gives: a list, with the ways of IPython to have it as text."""

    n = nlstr = property("\n".join)
    s = spstr = property(" ".join)
    l = list = property(lambda self: self)  # noqa: E741


class Magics:
    def __init__(self, session):
        self.session = session
        self.own = {"line": {}, "cell": {}}  # what the owner's code or an extension taught
        self.reload = None
        self.been = [os.getcwd()]
        self.pip = None  # where packages go, while a shell runs that may add some

    names = property(lambda self: self.session.names)

    def learn(self, kind, name, f):
        self.own["cell" if "cell" in kind else "line"][name] = f
        if kind == "line_cell":
            self.own["line"][name] = f

    def find(self, kind, name):
        return self.own[kind].get(name) or getattr(self, f"{kind}_{name}", None)

    def before(self):
        """Before each cell."""
        if self.reload:
            self.reload.check()

    def after(self):
        if self.reload:
            self.reload.remember()

    def unknown(self, name, sign):
        why = ELSEWHERE.get(name)
        if why:
            raise Say(f"{sign}{name}: {why}")
        kind = "cell" if sign == "%%" else "line"
        known = [n[5:] for n in dir(self) if n.startswith(kind + "_")] + list(self.own[kind])
        near = difflib.get_close_matches(name, known, 1, 0.7)
        raise Say(f"There is no {sign}{name} here." + (f" Did you mean {sign}{near[0]}?" if near else ""))

    def magic(self, name, rest=""):
        f = self.find("line", name)
        if f:
            return f(self.fill(rest) if name not in ("time", "timeit") else rest)
        if name in QUIET:
            return None
        self.unknown(name, "%")

    def cell(self, name, args, body):
        f = self.find("cell", name)
        if f:
            return f(args, body)
        self.unknown(name, "%%")

    async def whole(self, how, code, name):
        """A cell that begins with %%something."""
        magic, args = how["name"], how["args"]
        run = lambda: self.session.run(self.session.parts(code, name))  # noqa: E731
        if magic in self.own["cell"]:
            return self.own["cell"][magic](args, how["body"] or code)
        if magic == "time":
            t = Clock()
            try:
                return await run()
            finally:
                t.say()
        if magic == "timeit":
            self.measure(args, code, name)
        elif magic == "capture":
            return await self.capture(args, run)
        elif magic == "prun":
            import cProfile

            with profile(cProfile.Profile()):
                await run()
        elif how["body"] or magic not in ("debug", "memit", "mprun"):
            return self.cell(magic, args, how["body"])
        else:
            self.unknown(magic, "%%")

    # ── Programs ─────────────────────────────────────────────────────────────

    def fill(self, text):
        """{name} and $name stand for what they hold in the session, as long as they hold something."""
        if "{" not in text and "$" not in text:
            return text
        frame = sys._getframe(1)
        while frame and frame.f_code.co_filename.startswith(os.path.dirname(__file__)):
            frame = frame.f_back
        here = {**self.names, **(frame.f_locals if frame else {})}

        def worked_out(m):
            if m[0] in ("{{", "}}"):
                return m[0][0]
            try:
                return str(eval(m[1] or m[2], here))
            except Exception:
                return m[0]

        return re.sub(r"\{\{|\}\}|\{([^{}\n]+)\}|(?<![\\$\w])\$([A-Za-z_]\w*)", worked_out, text)

    def shell(self, line):
        """!command: what it prints comes as it is printed."""
        line = self.fill(line)
        if self.is_pip(line):
            return
        code = self.run_shell(["/bin/bash" if os.path.exists("/bin/bash") else "/bin/sh", "-c", self.with_pip(line)])
        self.names["_exit_code"] = code

    def is_pip(self, line):
        m = re.match(r"^\s*(?:(?:\S*/)?python[\d.]*\s+-m\s+)?(?:uv\s+)?pip[\d.]*\s+(.*)$", line, re.S)
        if m and not re.search(r"[|&;<>]", re.sub(r"'[^']*'|\"[^\"]*\"", "", m[1])):
            self.line_pip(m[1])
            return True
        return False

    def with_pip(self, text):
        """A pip among other commands is that of this Python as well: `pip list | grep torch`."""
        text = re.sub(r"(?:\S*/)?python[\d.]*\s+-m\s+(?=pip\b)", "", text)
        to = re.search(r"(?m)(^|[;&|(])\s*pip[\d.]*\s", text) and self.session.ask("pip")
        if not to or to.get("why"):
            return text
        self.pip = to
        env = " ".join(f"{k}={shlex.quote(v)}" for k, v in to.get("env", {}).items())
        drop = "|".join(NOT_UV)
        return (
            f'pip() {{ c="$1"; shift; for a; do shift; case "$a" in {drop}) ;; *) set -- "$@" "$a";; esac; done; '
            f'{env} {shlex.quote(to["uv"])} pip "$c" --python {shlex.quote(to["python"])} "$@"; }}; pip3() {{ pip "$@"; }}\n{text}'
        )

    def settle(self):
        """A shell has ended that may have added packages."""
        if self.pip:
            to, self.pip = self.pip, None
            self.session.site(to.get("site"))
            self.packages(site=to.get("site"))

    def packages(self, names=(), site=None):
        """The desk hears that packages came or went: what checks the code looks for them again."""
        import sysconfig

        site = site or sysconfig.get_path("purelib")
        self.session.wire.say(t="packages", paths=[os.path.join(site, n) for n in names] or [site])

    def run_shell(self, command, feed=None, env=None, sift=lambda got: got):
        """`sift` sees what is printed first, and gives what the reader gets."""
        self.session.flush()
        ours, theirs = pty.openpty()
        fcntl.ioctl(theirs, termios.TIOCSWINSZ, struct.pack("HHHH", 40, COLS, 0, 0))
        tty = termios.tcgetattr(theirs)
        tty[1] &= ~termios.ONLCR  # lines end the way they were written
        termios.tcsetattr(theirs, termios.TCSANOW, tty)
        env = {**(env or os.environ), "TERM": "xterm-256color", "COLUMNS": str(COLS), "PAGER": "cat", "GIT_PAGER": "cat"}
        try:
            p = subprocess.Popen(command, stdin=subprocess.PIPE if feed is not None else subprocess.DEVNULL, stdout=theirs, stderr=theirs, env=env)
        except OSError as e:
            os.close(ours)
            raise Say(f"{command[0]} could not be started: {e.strerror}.") from None
        finally:
            os.close(theirs)
        send = self.session.wire.send
        keep = False
        try:
            if feed is not None:
                with contextlib.suppress(BrokenPipeError):
                    p.stdin.write(feed.encode())
                    p.stdin.close()
            gone = None
            while True:
                if select.select([ours], [], [], 0.05)[0]:
                    try:
                        got = os.read(ours, 1 << 16)
                    except OSError:  # nobody holds the other end anymore
                        break
                    send(1, sift(got))
                elif gone is None:
                    gone = time.monotonic() if p.poll() is not None else None
                elif time.monotonic() - gone > 0.2:
                    keep = True  # it left something behind that goes on: `!python -m http.server &`
                    break
            return p.wait()
        except KeyboardInterrupt:
            # The interrupt went to the command as well. It gets a moment, then it has to go.
            with contextlib.suppress(subprocess.TimeoutExpired):
                p.wait(1)
            for how in (signal.SIGTERM, signal.SIGKILL):
                if p.poll() is None:
                    p.send_signal(how)
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        p.wait(0.5)
            with contextlib.suppress(OSError):
                while select.select([ours], [], [], 0)[0]:
                    send(1, os.read(ours, 1 << 16))
            raise
        finally:
            if keep:
                self.session.loop.add_reader(ours, self.left, ours)
            else:
                os.close(ours)
            self.settle()

    def left(self, fd):
        try:
            got = os.read(fd, 1 << 16)
        except OSError:
            got = b""
        if got:
            self.session.wire.send(1, got)
        else:
            self.session.loop.remove_reader(fd)
            os.close(fd)

    def lines(self, line):
        """files = !ls"""
        p = subprocess.run(["/bin/sh", "-c", self.with_pip(self.fill(line))], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.names["_exit_code"] = p.returncode
        return Lines(p.stdout.decode("utf-8", "replace").splitlines())

    def line_sx(self, line):
        return self.lines(line)

    line_system = line_sx

    def cell_bash(self, args, body, command=("bash",)):
        out = None
        body = self.with_pip(body) if command[0] in ("bash", "sh") else body
        words = shlex.split(args)
        if "--out" in words:
            i = words.index("--out")
            out = words[i + 1]
            del words[i : i + 2]
        words = [w for w in words if w not in ("--no-raise-error", "--bg")]
        if out:
            p = subprocess.run([*command, *words], input=body.encode(), stdout=subprocess.PIPE)
            self.names[out] = p.stdout.decode("utf-8", "replace")
            code = p.returncode
        else:
            code = self.run_shell([*command, *words], feed=body)
        if code:
            raise Say(f"{command[0]} ended with exit code {code}.")

    def cell_sh(self, args, body):
        self.cell_bash(args, body, ("sh",))

    def cell_script(self, args, body):
        self.cell_bash("", body, shlex.split(args))

    def cell_python(self, args, body):
        self.cell_bash(args, body, (sys.executable, "-"))

    cell_python3 = cell_python

    def cell_perl(self, args, body):
        self.cell_bash(args, body, ("perl",))

    def cell_ruby(self, args, body):
        self.cell_bash(args, body, ("ruby",))

    def cell_sx(self, args, body):
        self.run_shell(["/bin/sh", "-c", self.fill(body)])

    cell_system = cell_sx

    # ── Packages ─────────────────────────────────────────────────────────────

    def line_pip(self, rest):
        """Into the Python that runs here, and at once within reach."""
        words = shlex.split(rest)
        if not words:
            raise Say("%pip install <name> adds a package.")
        what, rest = words[0], words[1:]
        if what not in ("install", "uninstall", "list", "show", "freeze"):
            raise Say(f"%pip {what} is not known here. It can install, uninstall, list, show and freeze.")
        to = self.session.ask("pip")
        if to.get("why"):
            raise Say(to["why"])
        rest = [w for w in rest if w not in NOT_UV]
        had = {w: version_of(w) for w in rest}
        env = {**os.environ, **to.get("env", {})}
        command = [to["uv"], "pip", what, "--python", to["python"]]
        with tempfile.TemporaryDirectory() as folder:
            if what == "install":
                for name in [n for w in rest for n in SILENT.get(module_of(w), ()) if version_of(n) is None]:
                    rest.append(name)
                command += self.fitting(command, rest, env, folder)
            list = Listed(module_of(w) for w in rest)
            code = self.run_shell([*command, *rest], env=env, sift=list)
            self.session.wire.send(1, list.end())
        if code:
            raise Say(f"pip {what} failed.")
        self.session.site(to.get("site"))
        if what in ("install", "uninstall"):
            self.packages([module_of(w) for w in rest if re.match(r"[A-Za-z]", w)], to.get("site"))
        if what == "install":
            again = sorted({module_of(w) for w in rest if module_of(w) in sys.modules and version_of(w) != had[w]})
            if again:
                print(f"{' and '.join(again)} was imported before: start the session afresh to use the new version.")

    def fitting(self, command, rest, env, folder):
        """What pip has to be told besides; `rest` may get versions. A package may ask for exact versions of others that are
        older than this Python and were never made for it: `d2l==1.0.3` wants the numpy of 2022. Then the newest of those is
        taken, and said to be. Asked for without a version, such a package would quietly come in one from years ago."""
        ready = [x for p in LARGE for x in ("--only-binary", p)]

        def dry(words, *more):
            words = [w for w in words if w not in ("-q", "--quiet")]
            p = subprocess.run([*command, "--dry-run", *more, *words], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
            return p.returncode == 0, " ".join(p.stderr.split())

        def missing(said):
            m = re.search(r"\b([\w.-]+)==([\w.]+) has no (?:usable )?wheels.*? and (?:all versions of )?([\w-]+)\S* depends? on \1\b", said)
            return m and m.groups()

        ok, said = dry(rest, *ready)
        gone = missing(said)
        if ok:
            for i, name in named(rest):
                version = lambda said: (re.search(rf"\+ {re.escape(name)}==(\S+)", said) or [0, ""])[1]
                where = [w for k, w in enumerate(rest) if w[0] == "-" or (k and rest[k - 1] in TAKES[-5:])]  # where packages come from
                mine, newest = version(said), version(dry([*where, name], "--no-deps")[1])
                if mine and newest and mine != newest:
                    exact = [*rest[:i], f"{rest[i]}=={newest}", *rest[i + 1 :]]
                    if gone := missing(dry(exact, *ready)[1]):
                        rest[:] = exact
                        break
            if not gone:
                return ready
        python = "{}.{}".format(*sys.version_info)
        if not gone:
            if m := re.search(r"\b([\w.-]+)==([\w.]+) has no (?:usable )?wheels", said):
                raise Say(f"{m[1]} {m[2]} was never made for Python {python}. Without a version you get the newest.")
            return []  # pip says itself what is wrong
        what, version, by = gone
        print(f"{by} asks for {what} {version}, which was never made for Python {python}. The newest versions are taken instead.")
        file = os.path.join(folder, "newest.txt")
        with open(file, "w") as f:
            f.write("\n".join(LARGE))
        return [*ready, "--overrides", file]

    line_uv = lambda self, rest: self.is_pip("uv " + rest) or self.shell("uv " + rest)  # noqa: E731
    line_conda = line_mamba = line_micromamba = lambda self, rest: self.line_pip(re.sub(r"(^|\s)(-y|--yes|-c \S+)(?=\s|$)", " ", rest))  # noqa: E731

    # ── Time ─────────────────────────────────────────────────────────────────

    def line_time(self, code):
        parts = self.session.parts(code, "<timed>")
        t = Clock()
        try:
            value = None
            for p in parts:
                value = eval(p, self.names)
            return value
        finally:
            t.say()

    def line_timeit(self, rest):
        o, code = options(rest, "n:r:qo")
        return self.measure(rest[: len(rest) - len(code)], code, "<timed>", o)

    def measure(self, args, code, name, o=None):
        import timeit

        o = o if o is not None else options(args, "n:r:qo")[0]
        t = timeit.Timer(timer=time.perf_counter)
        # The code as the body of a loop, with the names of the session around it.
        body = ast.parse(code, name).body
        if not body:
            raise Say("There is nothing to measure.")
        shape = ast.parse("def inner(_it, _timer):\n    _t0 = _timer()\n    for _i in _it: pass\n    _t1 = _timer()\n    return _t1 - _t0")
        shape.body[0].body[1].body = body
        space = {}
        kept = self.names.get("inner", space)
        exec(compile(shape, name, "exec"), self.names, space)
        if kept is not space:
            self.names["inner"] = kept
        t.inner = space["inner"]
        repeat = int(o.get("r", 7))
        n = int(o.get("n", 0)) or t.autorange()[0]
        each = [x / n for x in t.repeat(repeat, n)]
        mean = sum(each) / len(each)
        off = (sum((x - mean) ** 2 for x in each) / len(each)) ** 0.5
        if "q" not in o:
            print(f"{spent(mean)} ± {spent(off)} each ({repeat} runs, {n:,} loop{'s' if n > 1 else ''} each)")
        if "o" in o:
            import types

            return types.SimpleNamespace(average=mean, stdev=off, best=min(each), worst=max(each), all_runs=each, loops=n, repeat=repeat)

    async def capture(self, args, run):
        words = [w for w in args.split() if not w.startswith("-")]
        out, err, shown = io.StringIO(), io.StringIO(), []
        self.session.shows.caught = shown
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.session.give(await run())
        finally:
            self.session.shows.caught = None
            if words:
                self.names[words[0]] = Captured(out.getvalue(), err.getvalue(), shown, self.session)

    def line_prun(self, code):
        import cProfile

        with profile(cProfile.Profile()):
            exec(compile(code, "<timed>", "exec"), self.names)

    # ── Files and folders ────────────────────────────────────────────────────

    def cell_writefile(self, args, body):
        words = shlex.split(self.fill(args))
        more = bool({"-a", "--append"} & set(words))
        words = [w for w in words if w not in ("-a", "--append")]
        if len(words) != 1:
            raise Say("%%writefile needs the name of a file.")
        path = os.path.expanduser(words[0])
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a" if more else "w", encoding="utf-8") as f:
            f.write(body if body.endswith("\n") or not body else body + "\n")
        print(f"{'Added to' if more else 'Written:'} {path}")

    cell_file = cell_writefile

    def line_cd(self, to):
        to = to.strip().strip("'\"")
        if to in ("", "-q"):
            to = "~"
        if to == "-":
            to = self.been[-2] if len(self.been) > 1 else "."
        try:
            os.chdir(os.path.expanduser(to))
        except OSError as e:
            raise Say(f"There is no folder {to} to go to: {e.strerror}.") from None
        self.been.append(os.getcwd())
        print(os.getcwd())

    def line_pwd(self, _):
        return os.getcwd()

    def line_run(self, rest):
        import runpy

        words = shlex.split(rest)
        words = words[1:] if words[:1] == ["-i"] else words
        if not words:
            raise Say("%run needs the name of a file.")
        path = words[0] if os.path.exists(words[0]) else words[0] + ".py"
        if not os.path.exists(path):
            raise Say(f"There is no file {words[0]}.")
        if path.endswith(".ipynb"):
            raise Say("A notebook cannot be run from another one here. Open it, or save its code as a .py file.")
        argv, sys.argv = sys.argv, [path, *words[1:]]
        try:
            got = runpy.run_path(path, run_name="__main__")
        finally:
            sys.argv = argv
            sys.modules["__main__"] = self.session.main
        self.names.update({k: v for k, v in got.items() if not k.startswith("__")})

    def cell_html(self, _, body):
        self.session.shows.send({"text/html": body})

    cell_HTML = cell_html

    def cell_markdown(self, _, body):
        self.session.shows.send({"text/markdown": body})

    def cell_latex(self, _, body):
        self.session.shows.send({"text/latex": body})

    def cell_svg(self, _, body):
        self.session.shows.send({"image/svg+xml": body})

    cell_SVG = cell_svg

    def cell_javascript(self, _, body):
        self.session.shows.send({"text/html": f"<script>{body}</script>"})

    cell_js = cell_javascript

    # ── The session itself ───────────────────────────────────────────────────

    def line_env(self, rest):
        rest = rest.strip()
        if not rest:
            return dict(os.environ)
        name, eq, value = rest.partition("=" if "=" in rest else " ")
        if not eq:
            return os.environ.get(name)
        os.environ[name.strip()] = value.strip()
        print(f"{name.strip()}={value.strip()}")

    line_set_env = line_env

    def line_who(self, _=""):
        from . import look

        print("  ".join(x["name"] for x in look.names(self.names)) or "No names yet.")

    def line_whos(self, _=""):
        from . import look

        rows = [(x["name"], x["type"], x.get("size", ""), x.get("value", "")) for x in look.names(self.names)]
        wide = [max(len(r[i]) for r in rows) for i in range(3)] if rows else []
        print("\n".join("  ".join([*(r[i].ljust(wide[i]) for i in range(3)), r[3][:60]]).rstrip() for r in rows) or "No names yet.")

    def line_reset(self, _=""):
        for name in [n for n in self.names if n[:2] != "__"]:
            del self.names[name]
        self.session.out.clear()
        self.names.update(In=self.session.sources, Out=self.session.out)

    def line_xdel(self, name):
        self.names.pop(name.strip(), None)

    def line_load_ext(self, name):
        name = name.strip()
        if name == "autoreload":
            self.line_autoreload("")
        elif name not in QUIET_EXTENSIONS:
            try:
                m = importlib.import_module(name)
            except ImportError as e:
                raise Say(f"The extension {name} is not here: {e}.") from None
            if hasattr(m, "load_ipython_extension"):
                from . import shim

                m.load_ipython_extension(shim.shell)

    line_reload_ext = line_load_ext

    def line_autoreload(self, how):
        from .reload import Reload

        how = how.strip()
        if how in ("0", "off"):
            self.reload = None
        else:
            self.reload = self.reload or Reload()
            if how in ("", "now"):
                self.reload.check()

    def line_lsmagic(self, _=""):
        for kind, sign in (("line", "%"), ("cell", "%%")):
            print("  ".join(sorted(sign + n[5:] for n in dir(self) if n.startswith(kind + "_"))))

    def line_pinfo(self, name):
        self.about(name.strip(), "?")

    def line_pinfo2(self, name):
        self.about(name.strip(), "??")

    # ── name? ────────────────────────────────────────────────────────────────

    def about(self, name, marks):
        import inspect

        if "*" in name:
            import fnmatch

            print("\n".join(sorted(n for n in {**vars(__import__("builtins")), **self.names} if fnmatch.fnmatch(n, name))))
            return
        if name.startswith("%"):
            f = self.find("cell" if name[:2] == "%%" else "line", name.lstrip("%"))
            print(inspect.getdoc(f) or f"{name} is known here.") if f else self.unknown(name.lstrip("%"), "%")
            return
        try:
            value = eval(name, self.names)
        except Exception as e:
            raise Say(f"{name} is not known here: {e}.") from None
        blocks = []
        if callable(value):
            try:
                blocks.append(f"```python\n{name.rpartition('.')[2]}{inspect.signature(value)}\n```")
            except (ValueError, TypeError):
                pass
        else:
            text = repr(value)
            blocks.append(f"```python\n{text[:400]}{'…' if len(text) > 400 else ''}\n```")
        kind = f"`{type(value).__module__}.{type(value).__name__}`".replace("`builtins.", "`")
        if marks == "??":
            try:
                blocks.append(f"```python\n{inspect.getsource(value).rstrip()}\n```")
            except (OSError, TypeError):
                marks = "?"
        if marks == "?":
            doc = inspect.getdoc(value)
            blocks.append(f"```text\n{doc}\n```" if doc else "There is no description of it.")
        with contextlib.suppress(TypeError, OSError):
            where = inspect.getsourcefile(value)
            if where and where[0] != "<":
                kind += f" in `{where}`"
        blocks.append(kind)
        self.session.shows.send({"text/markdown": "\n\n".join(blocks), "text/plain": inspect.getdoc(value) or ""})


# Said and done with: about how a notebook looks elsewhere, or about what is so here anyway.
QUIET = {"matplotlib", "config", "precision", "gui", "colors", "xmode", "automagic", "pdb", "pylab", "alias", "alias_magic", "aimport", "tensorboard_quiet", "unload_ext", "logstart", "logstop", "doctest_mode", "flow"}
QUIET_EXTENSIONS = {"tensorboard_quiet", "google.colab.data_table"}
ELSEWHERE = {
    "debug": "the debugger works on files. Open the debug panel for this one.",
    "tensorboard": "start it in the terminal with `tensorboard --logdir …`, its page opens from the ports.",
    "tensorflow_version": "Colab alone has several versions to choose from. Install the one you want with %pip.",
    "R": "it needs R and the package rpy2.",
    "sql": "it needs the package ipython-sql, and `%load_ext sql` before.",
    "store": "values are not kept between sessions here.",
    "history": "the cells above are the history.",
    "load": "open the file beside this one instead.",
    "edit": "write it in a cell.",
    "memit": "it needs the package memory_profiler, and `%load_ext memory_profiler` before.",
    "mprun": "it needs the package memory_profiler, and `%load_ext memory_profiler` before.",
    "lprun": "it needs the package line_profiler, and `%load_ext line_profiler` before.",
}


class Captured:
    def __init__(self, out, err, shown, session):
        self.stdout, self.stderr, self.shown, self.session = out, err, shown, session

    outputs = property(lambda self: self.shown)

    def __str__(self):
        return self.stdout

    def show(self):
        sys.stdout.write(self.stdout)
        sys.stderr.write(self.stderr)
        for m in self.shown:
            self.session.wire.say(**m)

    __call__ = show


class Clock:
    def __init__(self):
        self.cpu, self.wall = time.process_time(), time.perf_counter()

    def say(self):
        wall, cpu = time.perf_counter() - self.wall, time.process_time() - self.cpu
        print(f"{spent(wall)}, {spent(cpu)} of them computing" if wall > 0.001 and cpu < wall * 0.9 else spent(wall))


@contextlib.contextmanager
def profile(p):
    import pstats

    p.enable()
    try:
        yield
    finally:
        p.disable()
        pstats.Stats(p, stream=sys.stdout).strip_dirs().sort_stats("tottime").print_stats(25)


def options(text, known):
    """-n 10 -r3 at the beginning of a line, and what follows."""
    out = {}
    rest = text.lstrip()
    while True:
        m = re.match(r"-([a-z])(?:\s*(\d+))?(?:\s+|$)", rest)
        if not m or m[1] not in known:
            return out, rest
        out[m[1]] = m[2] or ""
        rest = rest[m.end() :]


class Listed:
    """A line for every package that came or went stands at the end. Those one asked for are worth reading; of a hundred others
    their number is."""

    COLOR = rb"(?:\x1b\[[\d;]*m|[ \t])*"
    LINE = re.compile(COLOR + rb"[+~-]" + COLOR + rb"([\w.-]+)" + COLOR + rb"==")
    PART = re.compile(rb"(?:\x1b(?:\[[\d;]*m?)?|[ \t])*(?:[+~-].*)?$", re.S)
    MOST = 8

    def __init__(self, asked):
        self.asked = set(asked)
        self.rest = b""
        self.all = []

    def __call__(self, got):
        *lines, last = (self.rest + got).split(b"\n")
        out = []
        for l in lines:
            if self.LINE.match(l):
                self.all.append(l)
            else:
                out.append(l + b"\n")
        # What may become such a line waits for its end; a progress bar does not.
        self.rest = last if self.PART.match(last) else b""
        return b"".join(out) + (b"" if self.rest else last)

    def end(self):
        show = self.all
        if len(show) > self.MOST:
            mine = [l for l in show if module_of(self.LINE.match(l)[1].decode()) in self.asked]
            show = mine or show[: self.MOST - 2]
            show = [*show, b"   and %d others" % (len(self.all) - len(show))]
        return b"".join(l + b"\n" for l in show) + self.rest


def adopt(magics):
    """A pip that the code of a cell starts itself, `subprocess.run([sys.executable, "-m", "pip", "install", …])`, is that of
    `%pip`: the system's Python would refuse it, and what it added would not be within reach."""
    session, popen, system = magics.session, subprocess.Popen, os.system

    class Popen(popen):
        after = None

        def __init__(self, args, *more, **how):
            with contextlib.suppress(Exception):
                args = self.meant(args, how)
            super().__init__(args, *more, **how)

        def meant(self, args, how):
            if threading.current_thread() is not threading.main_thread():
                return args
            if isinstance(args, str):
                self.after = magics.settle
                return magics.with_pip(args) if how.get("shell") else args
            words = [os.fspath(a) for a in args]
            if words[0] == sys.executable or re.fullmatch(r"python[\d.]*", words[0]):
                words = words[2:] if words[1:3] == ["-m", "pip"] else [""]
            if not re.fullmatch(r"pip[\d.]*", words[0]) or words[1:2] not in (["install"], ["uninstall"], ["list"], ["show"], ["freeze"]):
                return args
            to = session.ask("pip")
            if to.get("why"):
                return args
            env = {**(how.get("env") or os.environ), **to.get("env", {})}
            command, rest = [to["uv"], "pip", words[1], "--python", to["python"]], [w for w in words[2:] if w not in NOT_UV]
            if words[1] == "install":
                self.folder = tempfile.TemporaryDirectory()
                command += magics.fitting(command, rest, env, self.folder.name)
            self.after = lambda: (session.site(to.get("site")), magics.packages([module_of(w) for w in rest if w[0].isalpha()], to.get("site")))
            how["env"] = env
            return [*command, *rest]

        def wait(self, *a, **k):
            code = super().wait(*a, **k)
            after, self.after = self.after, None
            if after:
                after()
            return code

    def shell(line):
        try:
            return system(magics.with_pip(line))
        finally:
            magics.settle()

    subprocess.Popen, os.system = Popen, shell


# Options of pip that take the next word with them.
TAKES = ("-r", "-c", "-e", "-t", "--requirement", "--constraint", "--editable", "--target", "-i", "-f", "--index-url", "--extra-index-url", "--find-links")


def named(words):
    """Packages that were asked for by name alone, and where they stand."""
    for i, w in enumerate(words):
        if re.fullmatch(r"[A-Za-z][\w.-]*(\[[^\]]*\])?", w) and not os.path.exists(w) and (not i or words[i - 1] not in TAKES):
            yield i, re.sub(r"\[.*", "", w).lower().replace("_", "-")


def module_of(word):
    return re.split(r"[\[<>=!~ ]", word)[0].replace("-", "_").lower()


def version_of(word):
    """Which version of a package is within reach."""
    import importlib.metadata

    importlib.invalidate_caches()
    with contextlib.suppress(Exception):
        return importlib.metadata.version(re.split(r"[\[<>=!~ ]", word)[0])
