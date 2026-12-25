# %autoreload: what the owner changed in their own files counts from the next cell on, for things made before as well.
import importlib
import os
import site
import sys
import sysconfig
import types

THEIRS = tuple({sysconfig.get_paths()["stdlib"], *site.getsitepackages(), site.getusersitepackages(), os.path.dirname(os.path.dirname(__file__))})


class Reload:
    def __init__(self):
        self.times = {}
        self.remember()

    def files(self):
        """The owner's own modules, and when each was last changed."""
        for name, m in list(sys.modules.items()):
            file = getattr(m, "__file__", None)
            if not isinstance(m, types.ModuleType) or not file or not file.endswith(".py") or file.startswith(THEIRS):
                continue
            if name == "__main__":
                continue
            try:
                yield name, m, os.stat(file).st_mtime_ns
            except OSError:
                continue

    def remember(self):
        for name, _, now in self.files():
            self.times.setdefault(name, now)

    def check(self):
        for name, m, now in self.files():
            if self.times.setdefault(name, now) != now:
                self.times[name] = now
                self.again(name, m)

    def again(self, name, m):
        old = dict(vars(m))
        try:
            importlib.reload(m)
        except Exception as e:
            print(f"{name} could not be loaded again, its last version stays: {type(e).__name__}: {e}", file=sys.stderr)
            vars(m).update(old)
            return
        swaps = {}
        for key, was in old.items():
            now = vars(m).get(key)
            if now is not None and now is not was and getattr(was, "__module__", None) == name:
                renew(was, now)
                swaps[id(was)] = now
        # `from module import name` in a cell or in another file of the owner's.
        for other in [sys.modules["__main__"], *[sys.modules[n] for n in self.times if n in sys.modules]]:
            for key, v in list(vars(other).items()):
                if id(v) in swaps and other is not m:
                    vars(other)[key] = swaps[id(v)]


def renew(was, now):
    """Things made with the old class, and references kept elsewhere, do what the new one does."""
    if isinstance(was, types.FunctionType) and isinstance(now, types.FunctionType):
        for part in ("__code__", "__defaults__", "__kwdefaults__", "__doc__", "__dict__"):
            try:
                setattr(was, part, getattr(now, part))
            except (AttributeError, ValueError):  # another number of closed-over names
                pass
    elif isinstance(was, type) and isinstance(now, type):
        for key, new in list(vars(now).items()):
            if key in ("__dict__", "__weakref__", "__doc__"):
                continue
            old = vars(was).get(key)
            if isinstance(old, types.FunctionType) and isinstance(new, types.FunctionType):
                renew(old, new)
            else:
                try:
                    setattr(was, key, new)
                except (AttributeError, TypeError):
                    pass
        for key in [k for k in vars(was) if k not in vars(now)]:
            try:
                delattr(was, key)
            except (AttributeError, TypeError):
                pass
        for thing in instances(was):
            try:
                thing.__class__ = now
            except TypeError:
                pass


def instances(kind):
    import gc

    return [x for x in gc.get_referrers(kind) if type(x) is kind]
