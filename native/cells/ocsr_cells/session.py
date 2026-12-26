# One session: it takes cells one after the other, runs them where all others ran, and says what they gave.
#
# Everything happens in the main thread, inside an asyncio loop: a cell is a task of it, so `await` works in a cell and
# what a cell started with create_task goes on between the cells.
import ast
import asyncio
import builtins
import faulthandler
import importlib
import inspect
import linecache
import os
import signal
import site
import sys
import time
import types

from . import look, shim, widgets, wrong
from . import shows as display
from .know import Know
from .magics import Magics, adopt
from .wire import IN, Asked, Stream, Wire
from .wrong import Say

FUTURE = sum(getattr(__import__("__future__"), n).compiler_flag for n in __import__("__future__").all_feature_names)


class Session:
    def __init__(self):
        self.wire = Wire()
        self.home = os.getcwd()
        self.stdout, self.stderr = Stream(self.wire, 1), Stream(self.wire, 2)
        self.stdout.other, self.stderr.other = self.stderr, self.stdout
        sys.stdout = sys.__stdout__ = self.stdout
        sys.stderr = sys.__stderr__ = self.stderr
        sys.stdin = Asked(self.input)
        faulthandler.enable(os.dup(2))  # a crash in C says in which line of Python it was
        self.main = types.ModuleType("__main__")
        self.names = self.main.__dict__
        self.names["__builtins__"] = builtins
        sys.modules["__main__"] = self.main
        self.shows = display.shows = display.Shows(self.wire)
        self.magics = Magics(self)
        self.controls = widgets.Controls(self)
        adopt(self.magics)
        shim.install(self)
        self.n = 0
        self.flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
        self.out = {}
        self.sources = [""]
        self.names.update(In=self.sources, Out=self.out)
        self.know = Know(self)
        self.last = [None] * 3  # what _, __ and ___ stand for
        self.shapes = None  # who looks at what the lines make, once a cell has run
        self.task = None  # the cell that runs, or what a control has set going
        self.inside = False  # its own code is at work, it does not wait for something
        self.stopped = 0.0  # when this cell was interrupted
        self.stops = 0  # interrupts that came
        self.idle = None  # what is done when nobody has moved a control for a moment
        builtins.display = self.shows.display
        builtins.get_ipython = shim.get_ipython
        builtins.input = self.input
        builtins.exit = builtins.quit = sys.exit
        builtins.__cells__ = self.magics
        signal.signal(signal.SIGINT, self.interrupt)
        os.register_at_fork(before=self.flush, after_in_child=self.child)
        self.loop = Loop()
        asyncio.set_event_loop(self.loop)
        asyncio.run = nested(asyncio.run)

    def serve(self):
        self.loop.add_reader(IN, self.heard)
        self.base, self.found = set(sys.path), []
        self.wire.say(t="hello", pid=os.getpid(), version=".".join(map(str, sys.version_info[:3])), exe=sys.executable)
        self.loop.run_forever()
        self.flush()

    def heard(self):
        if self.wire.read():
            self.next()
        else:
            self.loop.stop()

    def next(self):
        """What the desk wants. A cell waits for the one before it, questions are answered in between."""
        waiting = []
        while self.wire.inbox:
            m = self.wire.inbox.pop(0)
            if m["do"] in ("run", "turn") and self.task:
                waiting.append(m)
            elif m["do"] in ("run", "turn"):
                self.task = self.loop.create_task(self.cell(m) if m["do"] == "run" else self.turn(m))
            elif m["do"] == "names":
                self.wire.say(t="names", list=look.names(self.names))
            elif m["do"] == "know":
                self.wire.reply(m["ask"], self.know.answer(m))
            elif m["do"] == "page":
                self.wire.say(t="page", ask=m["ask"], **self.page(m))
        self.wire.inbox = waiting

    def page(self, m):
        try:
            key = m["of"]
            value = self.names.get(key[1:]) if key[0] == "=" else self.shows.tables.get(key, lambda: None)()
            if value is None:
                return {"gone": True}
            return {"page": look.page(value, m["from"], m["count"])}
        except Exception as e:
            return {"why": f"{type(e).__name__}: {e}"}

    # ── A cell ───────────────────────────────────────────────────────────────

    async def cell(self, m):
        self.n = m["n"]
        said = await self.attempt(m, self.work(m))
        self.wire.say(t="done", n=self.n, **said)
        self.over()

    async def turn(self, m):
        """Somebody moved a control. What it sets going runs like a cell, and draws only for the page as it looks now."""
        self.shows.night = m["night"]
        said = await self.attempt(m, self.controls.turn(m))
        near(said.get("error", []))
        self.shows.night = None
        self.wire.say(t="turned", **said)
        figures = sys.modules.get("ocsr_cells.figures")
        if figures and figures.waiting:
            self.idle = self.loop.call_later(0.4, figures.twins, self.wire)
        self.over()

    def over(self):
        self.task = None
        self.loop.call_soon(self.next)

    async def attempt(self, m, work):
        """Runs it, and tells how it ended."""
        if self.idle:
            self.idle.cancel()
        self.stopped = 0.0
        early, self.stops = self.stops > m["stops"], m["stops"]
        self.controls.begin()
        began = time.perf_counter()
        error = None
        try:
            try:
                if early:  # it was stopped before it began
                    work.close()
                    raise KeyboardInterrupt
                await Steps(self, work)
            finally:
                self.inside = False
        except BaseException as e:
            error = e
        ms = (time.perf_counter() - began) * 1000
        self.shows.caught = None
        self.wire.forget_answers()
        said = {"ok": error is None}
        if isinstance(error, SystemExit) and not error.code:
            said["ok"] = True
        elif isinstance(error, SystemExit):
            code = error.code
            said["error"] = [{"name": "", "text": code if isinstance(code, str) else f"The code ended itself with exit code {code}.", "calls": []}]
        elif isinstance(error, KeyboardInterrupt) or self.stopped and isinstance(error, asyncio.CancelledError):
            said["stopped"] = True
            said["error"] = wrong.tell(error, self.home)[:1]
        elif error is not None:
            said["error"] = wrong.tell(error, self.home)
            sys.last_type, sys.last_value, sys.last_traceback = type(error), error, error.__traceback__
        self.flush()
        self.controls.end()
        return {"ms": round(ms, 1), **said}

    def fail(self, e):
        """An error that ends nothing. It is shown where things are shown now."""
        told = wrong.tell(e, self.home)
        near(told)
        self.flush()
        self.wire.say(t="error", error=told)

    async def work(self, m):
        name = f"<cell {self.n}>"
        source = m["source"]
        linecache.cache[name] = (len(source), None, [line + "\n" for line in source.split("\n")], name)
        self.sources += [""] * (self.n - len(self.sources)) + [source]
        self.watch()
        if m.get("file"):
            self.names["__file__"] = m["file"]
        self.site(m.get("site"))
        self.magics.before()
        shim.shell.events.trigger("pre_run_cell", None)
        try:
            how = m.get("how")
            if how:
                value = await self.magics.whole(how, m["code"], name)
            else:
                value = await self.run(self.parts(m["code"], name))
            self.give(value)
        finally:
            figures = sys.modules.get("ocsr_cells.figures")
            if figures:
                figures.rest(self.wire)
            self.magics.after()
            self.ways()
            shim.shell.events.trigger("post_execute")
            shim.shell.events.trigger("post_run_cell", None)

    def watch(self):
        """What the lines of a cell make is told while they run: native/along/ocsr_shapes.py."""
        if self.shapes is None:
            along = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "along")
            sys.path.insert(0, along)
            try:
                import ocsr_shapes

                self.shapes = ocsr_shapes
                self.shapes.begin(Made(self.wire), self.home)
            except Exception:
                self.shapes = False
            finally:
                sys.path.remove(along)
        if self.shapes:
            self.shapes.anew()

    def ways(self):
        """Where modules are found besides the usual places, `sys.path.append("../src")`: what checks the code looks there too."""
        found = [os.path.abspath(p) for p in sys.path if isinstance(p, str) and p and p not in self.base and os.path.isdir(p)]
        if found != self.found:
            self.found = found
            self.wire.say(t="path", paths=found)

    def parts(self, code, name):
        """The code of a cell: everything up to its last line, and that line when it has a value to show."""
        tree = compile(code, name, "exec", self.flags | ast.PyCF_ONLY_AST, dont_inherit=True)
        last = None
        if tree.body and isinstance(tree.body[-1], ast.Expr) and not quiet(code):
            last = ast.Expression(tree.body.pop().value)
        out = []
        if tree.body:
            out.append(compile(tree, name, "exec", self.flags, dont_inherit=True))
            self.flags |= out[0].co_flags & FUTURE
        if last:
            out.append(compile(last, name, "eval", self.flags, dont_inherit=True))
        return out

    async def run(self, parts):
        value = None
        for code in parts:
            value = eval(code, self.names)
            if code.co_flags & inspect.CO_COROUTINE:
                value = await value
        return value

    def give(self, value):
        """The value of a cell's last line."""
        if value is None:
            return
        if self.names.get("_", self.last[0]) is self.last[0]:  # unless the owner uses _ for something else
            self.last = [value, *self.last[:2]]
            self.names.update(zip(("_", "__", "___"), self.last))
        if getattr(value, "nbytes", 0) < 1 << 24:
            self.out[self.n] = self.names[f"_{self.n}"] = value
        figures = sys.modules.get("ocsr_cells.figures")
        if not (figures and figures.beside(value)) and not self.controls.beside(value):
            self.shows.show(value, final=True)

    def site(self, folder):
        """Packages that were added while this session lives."""
        if folder and folder not in sys.path:
            site.addsitedir(folder)
        importlib.invalidate_caches()

    def flush(self):
        self.stdout.flush()
        self.stderr.flush()
        if "ctypes" in sys.modules:  # what C libraries print waits in a buffer of their own
            try:
                sys.modules["ctypes"].CDLL(None).fflush(None)
            except (AttributeError, OSError):
                pass

    # ── Asking, and being interrupted ────────────────────────────────────────

    def input(self, prompt="", /, secret=False):
        self.flush()
        self.wire.say(t="input", prompt=str(prompt), secret=secret)
        text = self.wire.answer().get("text")
        if text is None:
            raise EOFError("There is nobody to answer.")
        return text

    def ask(self, what, **more):
        """Something the desk knows better."""
        self.wire.say(t="ask", what=what, **more)
        return self.wire.answer()

    def interrupt(self, *_):
        self.stops += 1
        # The desk repeats itself, for os.system() lets no interrupt through. One stop is one interrupt all the same.
        if not self.task or time.monotonic() - self.stopped < 1.5:
            return
        self.stopped = time.monotonic()
        if self.wire.inside:
            self.wire.interrupted = self.inside
        elif self.inside:
            raise KeyboardInterrupt
        if not self.inside:
            self.loop.call_soon_threadsafe(self.task.cancel)

    def child(self):
        """After a fork: Stop reaches this process as well, and it goes without a word."""
        self.wire.fork()
        self.controls.fork()
        signal.signal(signal.SIGINT, lambda *_: sys.exit(130))


class Made(list):
    """What a line of a cell made goes to the desk at once."""

    def __init__(self, wire):
        self.wire = wire

    def append(self, made):
        if made["f"].startswith("<cell ") and made["k"] != "crash":
            self.wire.say(t="made", n=int(made["f"][6:-1]), line=made["l"], kind=made["k"], of=made["v"])


def near(told):
    """Without the calls of a library that led to the owner's code: a control was moved, nobody wrote a call."""
    for w in told:
        own = [c.get("own") for c in w["calls"]]
        if True in own:
            w["calls"] = w["calls"][own.index(True) :]


def quiet(code):
    """Whether it ends in a semicolon: "do not show this"."""
    line = code.rstrip().rpartition("\n")[2]
    if ";" not in line:
        return False
    import io
    import tokenize

    last = ""
    try:
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER, tokenize.DEDENT):
                last = t.string
    except (tokenize.TokenError, SyntaxError):
        pass
    return last == ";"


class Steps:
    """Awaits a coroutine and keeps note of when its own code is at work: only then an interrupt may fall into it."""

    def __init__(self, session, work):
        self.session = session
        self.work = work

    def __await__(self):
        step, given = self.work.send, None
        while True:
            self.session.inside = True
            try:
                waits = step(given)
            except StopIteration as e:
                return e.value
            finally:
                self.session.inside = False
            try:
                step, given = self.work.send, (yield waits)
            except BaseException as e:
                step, given = self.work.throw, e


class Loop(asyncio.SelectorEventLoop):
    """`loop.run_until_complete(…)` in a cell: the loop runs already, so it goes on from in there."""

    def run_until_complete(self, future):
        if not self.is_running():
            return super().run_until_complete(future)
        future = asyncio.ensure_future(future, loop=self)
        ready = len(self._ready)
        outer = asyncio.current_task(self)
        asyncio.tasks._leave_task(self, outer)
        try:
            while not future.done():
                self._run_once()
        finally:
            asyncio.tasks._enter_task(self, outer)
            # The round this began in counts on as many as there were.
            while len(self._ready) < ready:
                done = asyncio.Handle(int, (), self)
                done._cancelled = True
                self._ready.append(done)
        return future.result()

    def close(self):
        if not self.is_running():  # programs close "their" loop when they are done
            super().close()


def nested(run):
    """asyncio.run(…) in a cell, which is inside a loop already."""

    def inner(main, **more):
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return run(main, **more)
        task = asyncio.current_task(loop)
        asyncio.tasks._leave_task(loop, task)
        asyncio.events._set_running_loop(None)
        try:
            return run(main, **more)
        finally:
            asyncio.events._set_running_loop(loop)
            asyncio.tasks._enter_task(loop, task)
            asyncio.set_event_loop(loop)

    inner.__name__ = inner.__qualname__ = "run"
    inner.__doc__ = run.__doc__
    return inner


__all__ = ["Session", "Say"]
