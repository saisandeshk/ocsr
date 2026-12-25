# What libraries expect of a notebook. They look for IPython; here they find this session under its names, whether IPython
# is installed or not. And a few of them are taught, right after they are imported, how to show things here.
import importlib.abc
import importlib.machinery
import importlib.util
import json
import sys
import types

from . import shows as display_
from .shows import DisplayHandle, png

shell = None  # the one of this session


def nothing(*_, **__):
    return None


class ZMQInteractiveShell:
    """What get_ipython() gives. Its name is what rich, tqdm and others ask for."""

    colors = "neutral"
    kernel = None
    ast_node_interactivity = "last_expr"

    def __init__(self, session):
        self.session = session
        self.config = {}
        self.events = Events()
        self.display_pub = types.SimpleNamespace(
            publish=display_.shows.publish_display_data, clear_output=display_.shows.clear_output
        )
        self.display_formatter = types.SimpleNamespace(
            formatters=Formatters(), format=lambda v, **_: display_.shows.bundle(v) or ({}, {})
        )

    user_ns = property(lambda self: self.session.names)
    user_global_ns = user_ns
    user_module = property(lambda self: sys.modules["__main__"])
    execution_count = property(lambda self: self.session.n)

    def run_line_magic(self, name, line="", *_):
        return self.session.magics.magic(name, line)

    def run_cell_magic(self, name, line, cell):
        return self.session.magics.cell(name, line, cell)

    def magic(self, line):
        name, _, rest = line.lstrip("%").partition(" ")
        return self.session.magics.magic(name, rest)

    def system(self, line):
        self.session.magics.shell(line)

    def getoutput(self, line, *_, **__):
        return self.session.magics.lines(line)

    def run_cell(self, code, *_, **__):
        exec(compile(code, "<run_cell>", "exec"), self.session.names)

    def ev(self, code):
        return eval(code, self.session.names)

    def ex(self, code):
        exec(code, self.session.names)

    def push(self, names, *_, **__):
        self.session.names.update(names if isinstance(names, dict) else {n: sys._getframe(1).f_locals[n] for n in names})

    def register_magic_function(self, f, magic_kind="line", magic_name=None):
        self.session.magics.learn(magic_kind, magic_name or f.__name__, f)

    def register_magics(self, *many):
        for m in many:
            m = m(self) if isinstance(m, type) else m
            for kind in ("line", "cell"):
                for name, f in getattr(m, "magics", {}).get(kind, {}).items():
                    self.session.magics.learn(kind, name, getattr(m, f) if isinstance(f, str) else f)

    def find_magic(self, name, kind="line"):
        return self.session.magics.find(kind, name)

    enable_gui = enable_matplotlib = enable_pylab = set_custom_exc = set_next_input = nothing

    def showtraceback(self, *_, **__):
        import traceback

        traceback.print_exc()


class Events:
    def __init__(self):
        self.callbacks = {}

    def register(self, event, f):
        self.callbacks.setdefault(event, []).append(f)

    def unregister(self, event, f):
        if f in self.callbacks.get(event, []):
            self.callbacks[event].remove(f)

    def trigger(self, event, *a):
        for f in list(self.callbacks.get(event, [])):
            try:
                f(*a)
            except TypeError:
                f()  # some take the result, some do not


class Formatters(dict):
    """formatters["image/png"].for_type(Kind, function)"""

    def __missing__(self, kind):
        def for_type(t, f=None):
            if f:
                display_.shows.kinds[t] = lambda v: ({kind: f(v), "text/plain": repr(v)}, {})

        self[kind] = types.SimpleNamespace(for_type=for_type, pop=nothing, enabled=True)
        return self[kind]


def get_ipython():
    return shell


# ── Without IPython ──────────────────────────────────────────────────────────


def simple(name, method, wrap=None):
    """A class that shows its text (or a file's, or an address') in one way: HTML, Markdown, …"""

    def __init__(self, data=None, url=None, filename=None, metadata=None, **_):
        if isinstance(data, str) and data.startswith(("http://", "https://")) and url is None and "\n" not in data:
            data, url = None, data
        if filename:
            with open(filename, encoding="utf-8") as f:
                data = f.read()
        elif data is None and url:
            from urllib.request import urlopen

            data = urlopen(url).read().decode()
        self.data = data

    def show(self):
        return wrap(self.data) if wrap else self.data

    return type(name, (), {"__init__": __init__, method: show, "__repr__": lambda self: f"<IPython.core.display.{name} object>"})


class Image:
    def __init__(self, data=None, url=None, filename=None, format=None, embed=None, width=None, height=None, retina=False, **_):
        if isinstance(data, str) and not filename and not url:
            filename, url, data = (None, data, None) if data.startswith(("http://", "https://")) else (data, None, None)
        elif data is not None and hasattr(data, "__fspath__"):
            filename, data = str(data), None
        if filename:
            with open(filename, "rb") as f:
                data = f.read()
        if url and embed:
            from urllib.request import urlopen

            data, url = urlopen(url).read(), None
        self.data, self.url, self.width, self.height = data, url, width, height
        self.format = format or ("jpeg" if (data or b"")[:2] == b"\xff\xd8" else "svg" if (data or b"").lstrip()[:4] in (b"<svg", b"<?xm") else "gif" if (data or b"")[:3] == b"GIF" else "png")

    def _repr_mimebundle_(self, include=None, exclude=None):
        import base64

        size = {k: v for k, v in (("width", self.width), ("height", self.height)) if v}
        if self.url:
            sizes = "".join(f' {k}="{v}"' for k, v in size.items())
            return {"text/html": f'<img src="{self.url}"{sizes}>'}
        if self.format == "svg":
            return {"image/svg+xml": self.data.decode()}
        if self.format == "gif":
            return {"image/gif": base64.b64encode(self.data).decode()}, {"image/gif": size}
        kind = "image/jpeg" if self.format in ("jpg", "jpeg") else "image/png"
        return {kind: self.data}, {kind: size}


class IFrame:
    def __init__(self, src, width="100%", height=400, extras=None, **params):
        from urllib.parse import urlencode

        self.src = src + ("?" + urlencode(params) if params else "")
        self.width, self.height = width, height

    def _repr_html_(self):
        return f'<iframe width="{self.width}" height="{self.height}" src="{self.src}" frameborder="0" allowfullscreen></iframe>'


class YouTubeVideo(IFrame):
    def __init__(self, id, width=560, height=315, **params):
        super().__init__(f"https://www.youtube.com/embed/{id}", width, height, **params)


class Audio:
    def __init__(self, data=None, filename=None, url=None, rate=None, autoplay=False, normalize=True, **_):
        import base64
        import io
        import wave

        if isinstance(data, str):
            filename, url, data = (None, data, None) if data.startswith("http") else (data, None, None)
        self.src = url
        if url:
            return
        kind = "audio/wav"
        if filename:
            import mimetypes

            kind = mimetypes.guess_type(filename)[0] or kind
            with open(filename, "rb") as f:
                data = f.read()
        elif not isinstance(data, bytes):
            import numpy as np

            if not rate:
                raise ValueError("rate must be specified when data is a numpy array or list of audio samples.")
            a = np.asarray(data, dtype=float)
            a = a.T if a.ndim == 2 else a
            top = np.abs(a).max() if normalize or not a.size else 1.0
            out = io.BytesIO()
            with wave.open(out, "wb") as w:
                w.setnchannels(a.shape[1] if a.ndim == 2 else 1)
                w.setsampwidth(2)
                w.setframerate(int(rate))
                w.writeframes((a / (top or 1.0) * 32767).astype("<i2").tobytes())
            data = out.getvalue()
        self.src = f"data:{kind};base64,{base64.b64encode(data).decode()}"

    def _repr_html_(self):
        return f'<audio controls src="{self.src}"></audio>'


class Video(Audio):
    def __init__(self, data=None, url=None, filename=None, embed=False, width=None, height=None, **_):
        import base64

        if isinstance(data, str):
            filename, url, data = (None, data, None) if data.startswith("http") else (data, None, None)
        if filename:
            with open(filename, "rb") as f:
                data = f.read()
        self.src = url or f"data:video/mp4;base64,{base64.b64encode(data).decode()}"
        self.size = "".join(f' {k}="{v}"' for k, v in (("width", width), ("height", height)) if v)

    def _repr_html_(self):
        return f'<video controls{self.size} src="{self.src}"></video>'


class JSON:
    def __init__(self, data=None, **_):
        self.data = json.loads(data) if isinstance(data, str) else data

    def _repr_markdown_(self):
        return "```json\n" + json.dumps(self.data, indent=2, default=str)[:200_000] + "\n```"


class Code:
    def __init__(self, data=None, filename=None, language=None, **_):
        if filename:
            with open(filename, encoding="utf-8") as f:
                data = f.read()
        self.data, self.language = data, language or "python"

    def _repr_markdown_(self):
        return f"```{self.language}\n{self.data}\n```"


def math(text):
    return text if text.lstrip().startswith("$") else f"$\\displaystyle {text.strip()}$"


def fill_display(m):
    s = display_.shows
    m.display, m.update_display, m.clear_output = s.display, s.update_display, s.clear_output
    m.publish_display_data, m.DisplayHandle = s.publish_display_data, DisplayHandle
    m.HTML = simple("HTML", "_repr_html_")
    m.Markdown = simple("Markdown", "_repr_markdown_")
    m.SVG = simple("SVG", "_repr_svg_")
    m.Latex = simple("Latex", "_repr_latex_")
    m.Math = simple("Math", "_repr_latex_", math)
    m.Javascript = simple("Javascript", "_repr_javascript_")
    m.Pretty = simple("Pretty", "__repr__")
    for kind in (Image, IFrame, YouTubeVideo, Audio, Video, JSON, Code):
        setattr(m, kind.__name__, kind)
    m.set_matplotlib_formats = m.set_matplotlib_close = nothing


def fill_ipython(m):
    m.get_ipython = get_ipython
    m.version_info = (9, 0, 0, "")
    m.__version__ = "9.0.0"
    from IPython import display

    m.display = display


def fill_magic(m):
    s = lambda kind: lambda f: (shell.register_magic_function(f, kind), f)[1] if callable(f) else (lambda g: (shell.register_magic_function(g, kind, f), g)[1])  # noqa: E731
    m.register_line_magic, m.register_cell_magic = s("line"), s("cell")
    m.register_line_cell_magic = lambda f: s("cell")(s("line")(f))
    m.needs_local_scope = lambda f: f

    def magics_class(c):
        c.magics = {k: {n: n for n, f in vars(c).items() if getattr(f, "_magic", None) == k} for k in ("line", "cell")}
        return c

    def mark(kind):
        def set_(f):
            if isinstance(f, str):
                return set_
            f._magic = kind
            return f

        return set_

    m.magics_class, m.line_magic, m.cell_magic = magics_class, mark("line"), mark("cell")
    m.Magics = type("Magics", (), {"__init__": lambda self, shell=None: setattr(self, "shell", shell)})


def fill_shell(m):
    m.InteractiveShell = type(
        "InteractiveShell",
        (),
        {"initialized": classmethod(lambda cls: True), "instance": classmethod(lambda cls, *_, **__: shell)},
    )


def fill_inline(m):
    m.set_matplotlib_formats = m.set_matplotlib_close = nothing


def fill_functions(m):
    fill_display(m)


STUBS = {
    "IPython": fill_ipython,
    "IPython.display": fill_display,
    "IPython.core": nothing,
    "IPython.core.display": fill_display,
    "IPython.core.display_functions": fill_functions,
    "IPython.core.getipython": lambda m: setattr(m, "get_ipython", get_ipython),
    "IPython.core.magic": fill_magic,
    "IPython.core.interactiveshell": fill_shell,
    "matplotlib_inline": nothing,
    "matplotlib_inline.backend_inline": fill_inline,
}

# ── After a library was imported ─────────────────────────────────────────────


def real_functions(m):
    s = display_.shows
    m.display, m.update_display, m.clear_output = s.display, s.update_display, s.clear_output
    m.publish_display_data = s.publish_display_data


def real_shell(m):
    c = m.InteractiveShell
    c.initialized = classmethod(lambda cls: True)
    c.instance = classmethod(lambda cls, *_, **__: shell)


def after_matplotlib(m):
    backend = "module://ocsr_cells.figures"
    m.rcParams["backend"] = backend
    use = m.use

    def ours(name, **more):
        # A window on the machine is of no use here: whatever asks for one gets pictures.
        gui = str(name).lower() in ("tkagg", "qtagg", "qt5agg", "qt4agg", "gtk3agg", "gtk4agg", "macosx", "wxagg", "webagg", "nbagg", "notebook", "inline", "widget")
        use(backend if gui or "inline" in str(name) else name, **more)

    m.use = ours


def after_figure(m):
    def draw(figure):
        from . import figures

        return figures.draw(figure)

    display_.shows.kinds[m.Figure] = draw


def after_context(m):
    # Functions of a cell exist only in this process. A child that begins from nothing (the default since Python 3.14)
    # cannot find them, one that is a copy can.
    if "fork" in m._concrete_contexts:
        m._default_context._default_context = m._concrete_contexts["fork"]


def after_tqdm(m):
    from tqdm import std

    m.tqdm = m.tqdm_notebook = std.tqdm
    m.trange = m.tnrange = std.trange


def after_plotly(m):
    m.renderers.default = "plotly_mimetype"

    def show(fig, renderer=None, validate=True, **more):
        import os

        import plotly

        bundle = m.PlotlyRenderer().to_mimebundle(m.validate_coerce_fig_to_dict(fig, validate))
        layout = getattr(fig, "layout", None)
        js = os.path.join(os.path.dirname(plotly.__file__), "package_data", "plotly.min.js")
        height = more.get("height") or getattr(layout, "height", None)
        display_.shows.send({**bundle, "text/plain": "A plotly figure"}, {"script": js, **({"height": height} if height else {})})

    m.show = show


def after_bokeh(m):
    def show(obj, state=None, *_, **__):
        from bokeh.embed import file_html
        from bokeh.resources import CDN

        display_.shows.send({"text/html": file_html(obj, CDN, ""), "text/plain": repr(obj)})

    m._show_with_state = show


def after_bokeh_notebook(m):
    m.load_notebook = nothing
    m.show_doc = lambda obj, *_: sys.modules["bokeh.io.showing"]._show_with_state(obj)


def after_altair(m):
    m.renderers.enable("html")


def after_getpass(m):
    m.getpass = lambda prompt="Password: ", stream=None, **_: shell.session.input(prompt, secret=True)


def after_pil(m):
    display_.shows.kinds[m.Image] = lambda im: ({"image/png": png(im), "text/plain": repr(im)}, {}) if im.width * im.height else None


AFTER = {
    "IPython.core.display_functions": real_functions,
    "IPython.core.display": lambda m: setattr(m, "display", display_.shows.display),
    "IPython.core.getipython": lambda m: setattr(m, "get_ipython", get_ipython),
    "IPython.core.interactiveshell": real_shell,
    "matplotlib_inline.backend_inline": fill_inline,
    "matplotlib": after_matplotlib,
    "matplotlib.figure": after_figure,
    "getpass": after_getpass,
    "multiprocessing.context": after_context,
    "tqdm.notebook": after_tqdm,
    "plotly.io._renderers": after_plotly,
    "bokeh.io.showing": after_bokeh,
    "bokeh.io.notebook": after_bokeh_notebook,
    "altair": after_altair,
    "PIL.Image": after_pil,
}


class Taught(importlib.abc.Loader):
    """A module's own loader, and one thing more after it."""

    def __init__(self, loader, then):
        self.loader = loader
        self.then = then

    def __getattr__(self, name):
        return getattr(self.loader, name)

    def create_module(self, spec):
        return self.loader.create_module(spec)

    def exec_module(self, module):
        module.__spec__.loader = module.__loader__ = self.loader
        self.loader.exec_module(module)
        try:
            self.then(module)
        except Exception as e:  # another version than those we know: it works as it came
            print(f"{module.__name__} could not be taught to show itself here: {e!r}", file=sys.stderr)


class Stub(importlib.abc.Loader):
    def create_module(self, spec):
        return None

    def exec_module(self, module):
        STUBS[module.__name__](module)


class Finder(importlib.abc.MetaPathFinder):
    def __init__(self):
        self.asking = set()

    def find_spec(self, name, path=None, target=None):
        if name in self.asking or name not in AFTER and name not in STUBS:
            return None
        self.asking.add(name)
        try:
            parent = sys.modules.get(name.rpartition(".")[0])
            # Below a stand-in there is nothing real to find.
            stub = parent is not None and isinstance(getattr(parent, "__loader__", None), Stub)
            spec = None if stub else importlib.util.find_spec(name)
        except (ImportError, ValueError):
            spec = None
        finally:
            self.asking.discard(name)
        if spec is None:
            return importlib.machinery.ModuleSpec(name, Stub(), is_package=True) if name in STUBS else None
        if name in AFTER and spec.loader:
            spec.loader = Taught(spec.loader, AFTER[name])
        return spec


def install(session):
    global shell
    shell = ZMQInteractiveShell(session)
    sys.meta_path.insert(0, Finder())
    for name in AFTER:
        if name in sys.modules:
            AFTER[name](sys.modules[name])
