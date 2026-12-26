"""Where matplotlib shows its figures when a program runs in the desk: each becomes a file, and the desk draws it beside
the code. Like closing the windows at once, plt.show() returns and the figures are gone. plt.pause() draws the same ones again."""
import os

from matplotlib._pylab_helpers import Gcf
from matplotlib.backend_bases import FigureManagerBase
from matplotlib.backends.backend_agg import FigureCanvasAgg

gone = 0


class FigureManager(FigureManagerBase):
    @classmethod
    def pyplot_show(cls, *, block=None):
        global gone
        managers = Gcf.get_all_fig_managers()
        for m in managers:
            figure = m.canvas.figure
            name = os.path.join(os.environ["OCSR_PLOTS"], f"{gone + m.num}.png")
            # Cropped to what is drawn, as notebooks do: otherwise a label at the edge is cut in half.
            figure.savefig(name + ".part", format="png", dpi=2 * figure.dpi, bbox_inches="tight", pad_inches=0.15)
            os.replace(name + ".part", name)
        if managers and block is not False:
            gone += max(m.num for m in managers)
            Gcf.destroy_all()


class FigureCanvas(FigureCanvasAgg):
    manager_class = FigureManager
