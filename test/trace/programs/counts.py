# A program that counts who holds its objects, and sees them go. Nobody else may hold any.
import gc
import sys
import weakref


class Thing:
    def __init__(self, name):
        self.name = name

    def __del__(self):
        print("gone", self.name)


def count(x):
    return sys.getrefcount(x)


def swap(box):
    old = box.pop()
    box.append(Thing("second"))
    kind = old.name
    old = None
    after = "after"
    return kind, after


def outer():
    a = []
    b = a
    print("list", sys.getrefcount(a), count(a))
    big = int("1000") * 7
    print("number", sys.getrefcount(big), count(big))
    text = "".join(["a", "b c"])
    print("text", sys.getrefcount(text), count(text))
    t = Thing("first")
    r = weakref.ref(t)
    box = [t]
    print("thing", sys.getrefcount(t), count(t))
    t = None
    print(swap(box), r() is None)
    print(len(gc.get_referrers(box)))
    box.clear()
    print("end")


outer()
m = [1, 2]
print(sys.getrefcount(m), count(m))
gc.collect()
print(len(gc.garbage), gc.isenabled())
