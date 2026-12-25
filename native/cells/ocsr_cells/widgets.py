# Controls: the ipywidgets of this Python, and this session as the notebook they believe to be in.
#
# ipywidgets talks through the package `comm`: every slider, and every part of one, opens a line of its own, says what it is,
# and after that only what is new. Here all these lines lead over the one wire there is. The desk hears of a control when it
# is shown, itself or something it is a part of: a program may make thousands that nobody ever sees.
import base64
import functools
import json
import math
import re
import sys
import threading
import time

from .wire import OUT

PART = re.compile(r'"IPY_MODEL_([\w-]+)"')
PACE = 0.02  # a loop may say a million times how far it is; the desk hears it so often
KEPT = {"output_type": "kept"}  # what an Output took in, among what it is told to show

controls = None  # those of this session


def coded(v):
    """What JSON has no word for."""
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {"base64": base64.b64encode(v).decode()}
    return v.tolist() if hasattr(v, "tolist") else str(v)


def finite(v):
    if isinstance(v, float) and not math.isfinite(v):
        return "NaN" if v != v else "Infinity" if v > 0 else "-Infinity"
    if isinstance(v, dict):
        return {k: finite(x) for k, x in v.items()}
    return [finite(x) for x in v] if isinstance(v, (list, tuple)) else v


def written(v):
    how = {"separators": (",", ":"), "default": coded, "allow_nan": False}
    try:
        return json.dumps(v, **how)
    except ValueError:
        return json.dumps(finite(v), **how)


def joined(parts):
    """An object of values that are JSON already."""
    return "{" + ",".join(f"{json.dumps(k)}:{v}" for k, v in parts.items()) + "}"


class Controls:
    def __init__(self, session):
        global controls
        controls = self
        self.session = session
        self.wire = session.wire
        self.lines = {}  # name → its line, for all there are
        self.into = []  # the Outputs that take what is printed now, the innermost last
        self.over = 0  # so many of them were there before this cell began, and are none of its business
        self.shown = set()  # what this cell has shown
        self.nth = 0  # how many figures the present place has got
        self.mover = None  # the control that was moved, while what hangs on it is done
        self.fork()

    def fork(self):
        self.news = {}  # name → what is new about it, as JSON
        self.gone = []
        self.lock = threading.RLock()
        self.telling = threading.RLock()  # one after the other, or something old would come last
        self.wake = threading.Event()
        self.runner = None

    # ── To the desk ──────────────────────────────────────────────────────────

    def hear(self, line, kind, data, buffers):
        """What ipywidgets says about one control."""
        name = line.comm_id
        if kind == "comm_close":
            self.lines.pop(name, None)
            if line.told:
                self.flush()
                with self.lock:
                    self.gone.append(name)
                self.stir()
            return
        state = data.get("state")
        if state is not None:
            state = dict(state)
            for path, b in zip(data.get("buffer_paths") or [], buffers or []):
                at = state
                for key in path[:-1]:
                    at = at[key]
                at[path[-1]] = b
        if kind == "comm_open":
            self.lines[name] = line
            line.state = {k: v for k, v in (state or {}).items() if v is not None}
            if "LinkModel" in str(line.state.get("_model_name")):  # nobody ever shows one
                self.tell(name)
        elif data.get("method") == "update":
            line.state.update(state)
            if line.told:
                self.note(name, state)
        elif data.get("method") == "custom" and line.told:
            self.flush()
            self.wire.say(t="custom", id=name, content=data.get("content"))
        # An "echo_update" says what the desk has just said itself.

    def note(self, name, state):
        new = {k: written(v) for k, v in state.items()}
        for text in new.values():
            for part in PART.findall(text):
                self.tell(part)
        with self.lock:
            self.news.setdefault(name, {}).update(new)
        self.stir()

    def tell(self, name):
        """The desk hears of a control, and through it of all that it is made of."""
        line = self.lines.get(name)
        if line and not line.told:
            line.told = True
            self.note(name, line.state)

    def show(self, name):
        self.tell(name)
        self.shown.add(name)
        self.flush()

    def stir(self):
        if not self.runner:
            self.runner = threading.Thread(target=self.run, name="controls", daemon=True)
            self.runner.start()
        self.wake.set()

    def run(self):
        while True:
            self.wake.wait()
            time.sleep(PACE)
            self.wake.clear()
            self.flush()

    def flush(self):
        if not self.news and not self.gone:
            return
        with self.telling:
            with self.lock:
                news, self.news = self.news, {}
                gone, self.gone = self.gone, []
            new = joined({n: joined(s) for n, s in news.items()})
            text = joined({"t": '"controls"', "news": new, "gone": json.dumps(gone)}) + "\n"
            try:
                self.wire.send(OUT, text.encode("utf-8", "replace"))
            except BaseException:  # an interrupt; perhaps it is said already, and twice is no harm
                with self.lock:
                    for n, s in news.items():
                        self.news[n] = {**s, **self.news.get(n, {})}
                    self.gone = gone + self.gone
                raise

    def beside(self, value):
        """Whether a cell's value is only the function that interact() hands back, under its controls."""
        line = callable(value) and getattr(getattr(value, "widget", None), "comm", None)
        return bool(line) and getattr(line, "comm_id", None) in self.shown

    # ── From the desk ────────────────────────────────────────────────────────

    async def turn(self, m):
        """Somebody moved a control, or pressed it."""
        line = self.lines.get(m["id"])
        if not line:
            return
        self.mover = m["id"]
        if "state" in m:
            line.state.update(m["state"])
            data = {"method": "update", "state": m["state"], "buffer_paths": []}
        else:
            data = {"method": "custom", "content": m["content"]}
        try:
            line.handle_msg({"header": {}, "metadata": {}, "content": {"comm_id": m["id"], "data": data}, "buffers": []})
        finally:
            figures = sys.modules.get("ocsr_cells.figures")
            if figures:
                figures.rest(self.wire)
            self.mover = None

    # ── What is printed and shown inside `with out:` ─────────────────────────

    def begin(self):
        """A cell or a turn begins. What a thread of an earlier one has open is not for it."""
        self.shown.clear()
        self.nth = 0
        self.over = len(self.into)
        if self.into:
            self.wire.say(t="into", id=None)

    def end(self):
        self.over = 0
        if self.into:
            self.wire.say(t="into", id=self.into[-1])
        self.flush()

    def enter(self, out):
        name = out.comm.comm_id if out.comm else None
        if name:
            self.tell(name)
            if KEPT not in out.outputs:
                out.outputs = (KEPT, *out.outputs)
        self.session.flush()
        self.into.append(name)
        self.nth = 0
        try:
            self.wire.say(t="into", id=name)
        except BaseException:
            self.leave()
            raise

    def leave(self):
        self.session.flush()
        if self.into:
            self.into.pop()
        self.wire.say(t="into", id=self.into[-1] if len(self.into) > self.over else None)

    def spot(self):
        """Where the next figure goes: those that follow each other in one place share it. (None, …): just in a cell."""
        self.nth += 1
        return (self.into[-1] if self.into else self.mover, self.nth)


# ── What libraries are taught, right after they are imported (shim.py) ───────


def after_comm(m):
    if not hasattr(m, "create_comm"):
        return  # a file of the reader's that has the same name
    from comm.base_comm import BaseComm, CommManager

    class Line(BaseComm):
        told = False

        def __init__(self, *a, **o):
            self.state = {}
            super().__init__(*a, **o)

        def publish_msg(self, msg_type, data=None, metadata=None, buffers=None, **_):
            controls.hear(self, msg_type, data or {}, buffers)

    manager = CommManager()
    m.create_comm = lambda *a, **o: Line(*a, **o)
    m.get_comm_manager = lambda: manager


def after_output(m):
    def enter(self):
        controls.enter(self)

    def leave(self, kind, e, trace):
        # What went wrong stands where it was to be shown. A stop and an exit go on: they are not meant for this place.
        wrong = isinstance(e, Exception)
        if wrong:
            controls.session.fail(e)
        controls.leave()
        return wrong or None

    m.Output.__enter__, m.Output.__exit__ = enter, leave


def after_interaction(m):
    def plots():
        figures = sys.modules.get("ocsr_cells.figures")
        if figures:
            figures.show()

    m.show_inline_matplotlib_plots = plots


def after_tqdm(m):
    if m.IProgress is None:  # without ipywidgets it prints its bars
        from tqdm import std

        m.tqdm = m.tqdm_notebook = std.tqdm
        m.trange = m.tnrange = std.trange
        return
    close = m.tqdm_notebook.close

    @functools.wraps(close)
    def whole(self):
        """A bar that goes when it is done goes with all its parts: a program may make ten thousand of them."""
        close(self)
        box = getattr(self, "container", None)
        if box is not None and box.comm is None:
            for part in box.children:
                for x in (part.layout, getattr(part, "style", None), part):
                    if x is not None:
                        x.close()
            box.layout.close()

    m.tqdm_notebook.close = whole


def after_autonotebook(m):
    """`from tqdm.auto import tqdm` asks for signs of ipykernel, which is not here."""
    from tqdm import notebook

    if notebook.IProgress is not None:
        m.tqdm, m.trange = notebook.tqdm, notebook.trange


AFTER = {
    "comm": after_comm,
    "ipywidgets.widgets.widget_output": after_output,
    "ipywidgets.widgets.interaction": after_interaction,
    "tqdm.notebook": after_tqdm,
    "tqdm.autonotebook": after_autonotebook,
}
