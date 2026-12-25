# The matplotlib backend of cells. Figures show at the end of a cell, or where plt.show() stands, twice as fine as the
# screen asks for, and once more for a dark page: ink that was black or white by default turns, what has a color stays.
import base64
import contextlib
import io
import itertools
import sys

from matplotlib._pylab_helpers import Gcf
from matplotlib.backend_bases import FigureManagerBase
from matplotlib.backends.backend_agg import FigureCanvasAgg

from . import shows as display
from . import widgets
from .shows import size_of

FINE = 2
MARGIN = 0.1  # inches around what is drawn, as savefig has it
CLEAR = (0.0, 0.0, 0.0, 0.0)


class FigureCanvas(FigureCanvasAgg):
    pass


FigureManager = FigureManagerBase


def new_figure_manager(num, *args, FigureClass=None, **kwargs):
    from matplotlib.figure import Figure

    return new_figure_manager_given_figure(num, (FigureClass or Figure)(*args, **kwargs))


def new_figure_manager_given_figure(num, figure):
    return FigureManager(FigureCanvas(figure), num)


def show(*_, **__):
    """plt.show()"""
    for manager in Gcf.get_all_fig_managers():
        display.shows.show(manager.canvas.figure)
    close()


def close():
    plt = sys.modules.get("matplotlib.pyplot")
    if plt and Gcf.figs:
        plt.close("all")


drawn = {}  # the figures this cell has shown
waiting = {}  # those whose other picture is still to be made, by place: its name, the figure, whether it is the dark one, its paper
names = itertools.count(1)
papers = {}  # what figures took up that followed each other in one place


def draw(figure):
    """({kind: data}, facts) for a figure that is shown, in the look of the page it is shown on."""
    if empty(figure):
        return {"text/plain": repr(figure)}, {}
    # A figure drawn again and again is an animation, and one under a control is about to be replaced: only the picture that
    # is looked at is made now, the other one when the hand rests.
    night = display.shows.night
    again = id(figure) in drawn or night is not None
    spot = widgets.controls.spot()
    box = paper(figure, spot)
    first = picture(figure, night, box)
    if first is None and night:  # it is dark by itself
        night = again = False
        first = picture(figure, False, box)
    other = None if again else picture(figure, True, box)
    drawn[id(figure)] = figure
    figure.stale = False  # from here on, what changes it
    w, h = size_of(first)
    data = {"text/plain": repr(figure)}
    facts = {"size": [round(w / FINE), round(h / FINE)]}
    if night:
        facts["dark"] = base64.b64encode(first).decode()
    else:
        data["image/png"] = first
    if other:
        facts["dark"] = base64.b64encode(other).decode()
    elif again:
        key = facts["later"] = str(next(names))
        waiting[id(figure) if night is None else spot] = (key, figure, not night, box)
    return data, facts


def paper(figure, spot):
    """The part of a figure that is drawn on: None for all of it, "tight" for what it needs. Under a control the next one gets
    as much as the one before it, or it would jump with every label that is a little wider."""
    if getattr(figure, "get_layout_engine", None) and figure.get_layout_engine():
        return None
    if spot[0] is None:
        return "tight"
    from matplotlib.transforms import Bbox

    old = figure.dpi
    figure.dpi = dots(figure)
    try:
        renderer = canvas_of(figure).get_renderer()
        with renderer._draw_disabled():  # only a drawing puts everything in its place
            figure.draw(renderer)
        need = figure.get_tightbbox(renderer).padded(MARGIN)
    finally:
        figure.dpi = old
    key = (*spot, *figure.get_size_inches())
    had = papers.get(key)
    if had is not None:
        both = Bbox.union([had, need])
        # Something else altogether begins anew.
        if need.width > 0.8 * both.width and need.height > 0.8 * both.height:
            need = both
    papers[key] = need
    return need


def dots(figure):
    return (getattr(figure, "_original_dpi", None) or figure.dpi) * FINE


def canvas_of(figure):
    return figure.canvas if isinstance(figure.canvas, FigureCanvasAgg) else FigureCanvasAgg(figure)


def beside(value):
    """Whether a cell's value is only what plotting functions hand back: [<Line2D …>] says nothing beside the figure."""
    from matplotlib.artist import Artist
    from matplotlib.container import Container
    from matplotlib.figure import Figure

    def of_figure(v, deep=0):
        if isinstance(v, (list, tuple)) and not isinstance(v, Container):
            return deep < 3 and any(of_figure(x, deep + 1) for x in v[:20])
        if getattr(v, "dtype", None) == object and getattr(v, "size", 0):  # plt.subplots(2, 2)[1]
            return of_figure(list(v.flat)[:1], deep + 1)
        return isinstance(v, (Artist, Container)) and not isinstance(v, Figure)

    return bool(Gcf.figs) and of_figure(value)


def rest(wire):
    """At the end of a cell: figures that are open show, unless they have been and look the same."""
    for manager in Gcf.get_all_fig_managers():
        figure = manager.canvas.figure
        if id(figure) not in drawn or figure.stale:
            display.shows.show(figure)
    close()
    drawn.clear()
    if display.shows.night is None:
        twins(wire)


def twins(wire):
    """What was drawn for one look of the page is drawn for the other."""
    while waiting:
        _, (key, figure, night, box) = waiting.popitem()
        other = picture(figure, night, box)
        if other:
            wire.say(t="twin", key=key, night=night, data=base64.b64encode(other).decode())


def empty(figure):
    return not (figure.axes or figure.lines or figure.texts or figure.images or figure.patches or getattr(figure, "subfigs", None))


def picture(figure, night, box):
    if night and lightness(figure.get_facecolor()) < 0.6:
        return None  # it is dark by itself
    out = io.BytesIO()
    with turned(figure) if night else contextlib.nullcontext():
        canvas_of(figure).print_figure(
            out,
            format="png",
            dpi=dots(figure),
            facecolor=CLEAR if night else figure.get_facecolor(),
            edgecolor=figure.get_edgecolor(),
            bbox_inches=box,
        )
    return out.getvalue()


# ── The dark picture ─────────────────────────────────────────────────────────


def lightness(c):
    from matplotlib.colors import to_rgb

    r, g, b = to_rgb(c)
    return 0.3 * r + 0.59 * g + 0.11 * b


def turn(c):
    """A color for a dark page: grays change ends, dark colors get lighter, others stay."""
    r, g, b = c[:3]
    a = c[3] if len(c) > 3 else 1.0
    if max(r, g, b) - min(r, g, b) < 0.06:
        v = 0.9 - 0.83 * (r + g + b) / 3
        return (v, v, min(1.0, v + 0.01), a)
    light = 0.3 * r + 0.59 * g + 0.11 * b
    if light < 0.3:
        mix = (0.3 - light) * 1.4
        return tuple(x + (1 - x) * mix for x in (r, g, b)) + (a,)
    return tuple(c)


# Where artists keep their colors.
NAMES = ("_color", "_facecolor", "_edgecolor", "_facecolors", "_edgecolors", "_markerfacecolor", "_markeredgecolor", "_gapcolor", "_hatch_color")


def turn_any(v):
    import numpy as np
    from matplotlib.colors import to_rgba, is_color_like

    if v is None or isinstance(v, str) and v in ("none", "auto", "face"):
        return v
    if isinstance(v, np.ndarray) and v.ndim == 2:
        return np.array([turn(row) for row in v]).reshape(v.shape[0], -1) if len(v) and len(v) < 20_000 else v
    if is_color_like(v):
        return turn(to_rgba(v))
    return v


@contextlib.contextmanager
def turned(figure):
    """The figure with its colors turned, and afterwards exactly as it was."""
    from matplotlib.collections import Collection, QuadMesh
    from matplotlib.legend import Legend
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Text

    kept = []
    leave = set()  # what lies on a picture was colored for the picture
    papers = {id(figure.patch)}
    for part in figure.findobj():
        if hasattr(part, "xaxis") and hasattr(part, "patch"):
            papers.add(id(part.patch))
            on = [c for c in part.get_children()]
            if part.images or any(isinstance(c, QuadMesh) for c in on):
                for c in [*part.lines, *part.patches, *part.texts, *part.collections]:
                    leave.add(id(c))
        elif hasattr(part, "patch") and hasattr(part, "subfigs"):
            papers.add(id(part.patch))
    frames = {id(x.get_frame()) for x in figure.findobj(Legend)}

    def set_(part, name, value):
        kept.append((part, name, part.__dict__[name]))
        part.__dict__[name] = value

    try:
        for part in figure.findobj():
            if id(part) in leave:
                continue
            own = part.__dict__
            if id(part) in papers:
                if lightness(own.get("_facecolor", (1, 1, 1))) > 0.6:
                    set_(part, "_facecolor", CLEAR)
                    if "_edgecolor" in own:
                        set_(part, "_edgecolor", turn_any(own["_edgecolor"]))
                continue
            if isinstance(part, Text):
                box = part.get_bbox_patch()
                if box is not None:
                    for name in ("_facecolor", "_edgecolor"):
                        set_(box, name, turn_any(box.__dict__[name]))
                set_(part, "_color", turn_any(own["_color"]))
            elif isinstance(part, (Line2D, Patch, Collection)):
                mapped = isinstance(part, Collection) and part.get_array() is not None
                if mapped and getattr(part, "colors", None) is not None and "_A" in own:
                    # contour(colors="k") takes the colors it was given from a map, at every drawing anew.
                    part.update_scalarmappable()
                    for name in ("_A", "_edge_is_mapped", "_face_is_mapped"):
                        set_(part, name, None if name == "_A" else False)
                    mapped = False
                for name in NAMES:
                    if name in own and not (mapped and "face" in name):
                        set_(part, name, turn_any(own[name]))
                if id(part) in frames:
                    set_(part, "_facecolor", (0.08, 0.08, 0.09, 0.85))
        yield
    finally:
        for part, name, value in reversed(kept):
            part.__dict__[name] = value
