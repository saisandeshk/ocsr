# How a value looks: every way it offers itself, by kind, as notebooks have always done it.
import base64
import io
import itertools
import os
import pprint
import reprlib
import struct
import sys

from . import widgets
from .wrong import cut

VIEW = "application/vnd.jupyter.widget-view+json"  # a control: widgets.py
METHODS = (
    ("text/html", "_repr_html_"),
    ("text/markdown", "_repr_markdown_"),
    ("image/svg+xml", "_repr_svg_"),
    ("image/png", "_repr_png_"),
    ("image/jpeg", "_repr_jpeg_"),
    ("text/latex", "_repr_latex_"),
    ("application/json", "_repr_json_"),
    ("application/javascript", "_repr_javascript_"),
    ("application/pdf", "_repr_pdf_"),
)
WIDE = 88
SOME = 1000


class Pretty(pprint.PrettyPrinter):
    def __init__(self):
        super().__init__(width=WIDE, compact=True, **({"sort_dicts": False} if sys.version_info >= (3, 8) else {}))


def plain(value):
    """What the interpreter would say, laid out when it is long, and not the whole of something endless."""
    kind = type(value)
    try:
        if kind in (list, tuple, set, frozenset, dict) and len(value) > SOME:
            some = itertools.islice(value.items() if kind is dict else value, SOME)
            text = Pretty().pformat(dict(some) if kind is dict else kind(some))
            return f"{text[:-1]},\n … and {len(value) - SOME:,} more{text[-1]}"
        text = repr(value)
        if kind in (list, tuple, set, frozenset, dict) and (len(text) > WIDE or "\n" in text):
            text = Pretty().pformat(value)
        return cut(text, 200_000)
    except RecursionError:
        return reprlib.repr(value)


def size_of(data):
    """Width and height of a PNG or JPEG, in its own dots."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data) and data[i] == 0xFF:
            if 0xC0 <= data[i + 1] <= 0xCF and data[i + 1] not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2 : i + 4])[0]
    return None


def written(kind, data):
    """As it travels, and as a notebook keeps it."""
    if isinstance(data, (bytes, bytearray, memoryview)):
        data = bytes(data)
        return data.decode("utf-8", "replace") if kind.startswith("text/") or kind.endswith("+xml") else base64.b64encode(data).decode()
    return data


class Shows:
    def __init__(self, wire):
        self.wire = wire
        self.kinds = {}  # type → function, for what others teach us
        self.tables = {}
        self.count = itertools.count(1)
        self.caught = None  # %%capture
        self.night = None  # while a control is moved: whether the page is dark

    def bundle(self, value):
        """({kind: data}, {kind: facts}), or None when it has shown itself."""
        teach = next((self.kinds[t] for t in type(value).__mro__ if t in self.kinds), None)
        if teach:
            made = teach(value)
            if made is not None:
                return made
        data, facts = {}, {}
        if not isinstance(value, type):
            own = getattr(value, "_ipython_display_", None)
            if callable(own):
                try:
                    own()
                    return None
                except NotImplementedError:
                    pass
            both = getattr(value, "_repr_mimebundle_", None)
            if callable(both):
                got = self.part(both, include=None, exclude=None)
                if isinstance(got, tuple):
                    got, facts = got[0], dict(got[1] or {})
                data.update(got or {})
            for kind, name in METHODS:
                if kind in data:
                    continue
                f = getattr(value, name, None)
                got = self.part(f) if callable(f) else None
                if isinstance(got, tuple) and len(got) == 2 and isinstance(got[1], dict):
                    got, facts[kind] = got
                if got is not None:
                    data[kind] = got
        data.setdefault("text/plain", plain(value))
        return data, facts

    @staticmethod
    def part(f, **o):
        # An object that answers every name ("mock.anything()") is not offering anything.
        try:
            got = f(**o)
        except NotImplementedError:
            return None
        return got if isinstance(got, (str, bytes, bytearray, dict, list, tuple)) else None

    def show(self, value, id=None, update=False, final=False, extra=None):
        made = self.bundle(value)
        if made is None:
            return
        about = self.table(value)
        self.send(*made, id=id, update=update, final=final, **({"table": about} if about else {}), **(extra or {}))

    def send(self, data, facts=None, id=None, update=False, final=False, **more):
        out = {k: written(k, v) for k, v in data.items() if v is not None}
        facts = {k: v for k, v in (facts or {}).items() if v}
        if "size" in facts:
            more["size"] = facts.pop("size")
        for kind in ("image/png", "image/jpeg"):
            if isinstance(out.get(kind), str):
                try:
                    dots = size_of(base64.b64decode(out[kind][:200_000] + "=" * (-len(out[kind][:200_000]) % 4)))
                except ValueError:
                    dots = None
                if dots:
                    f = facts.get(kind)
                    f = f if isinstance(f, dict) else {}
                    w = f.get("width") or dots[0]
                    more.setdefault("size", [w, f.get("height") or round(dots[1] * w / dots[0])])
        if VIEW in out:
            widgets.controls.show(out[VIEW]["model_id"])
        message = {"t": "show", "data": out, "facts": facts, **more}
        if id:
            message["id"] = id
        if update:
            message["update"] = True
        if final:
            message["value"] = True
        if self.caught is not None:
            self.caught.append(message)
        else:
            sys.stdout.flush()
            sys.stderr.flush()
            self.wire.say(**message)

    def table(self, value):
        """What can be opened as a table stays within reach for as long as it lives, and no longer."""
        from . import look

        about = look.shape(value)
        if not about:
            return None
        import weakref

        try:
            ref = weakref.ref(value)
        except TypeError:
            return None
        key = str(next(self.count))
        self.tables[key] = ref
        for old in [k for k, r in self.tables.items() if r() is None]:
            del self.tables[old]
        return {"id": key, "about": about}

    # What cells and libraries call.

    def display(self, *values, include=None, exclude=None, metadata=None, transient=None, display_id=None, raw=False, clear=False, update=False, **_):
        if clear:
            self.clear_output(wait=True)
        if display_id is True:
            display_id = os.urandom(8).hex()
        for v in values:
            if raw:
                self.send(dict(v), metadata, id=display_id, update=update)
            else:
                self.show(v, id=display_id, update=update)
        if display_id and not update:
            return DisplayHandle(display_id)

    def update_display(self, value, *, display_id, **more):
        self.display(value, display_id=display_id, update=True, **more)

    def publish_display_data(self, data, metadata=None, *, transient=None, update=False, **_):
        self.send(data, metadata, id=(transient or {}).get("display_id"), update=update)

    def clear_output(self, wait=False):
        if self.caught is not None:
            self.caught.clear()
            return
        sys.stdout.flush()
        sys.stderr.flush()
        widgets.controls.nth = 0
        self.wire.say(t="clear", wait=bool(wait))


class DisplayHandle:
    """What display(…, display_id=True) gives back: the same place, to be drawn again."""

    def __init__(self, display_id=None):
        self.display_id = display_id or os.urandom(8).hex()

    def __repr__(self):
        return f"<DisplayHandle display_id={self.display_id}>"

    def display(self, value, **more):
        shows.display(value, display_id=self.display_id, **more)

    def update(self, value, **more):
        shows.display(value, display_id=self.display_id, update=True, **more)


shows = None  # the one of this session


def png(picture):
    """A Pillow image, or anything that saves itself."""
    out = io.BytesIO()
    picture.save(out, "PNG")
    return out.getvalue()
