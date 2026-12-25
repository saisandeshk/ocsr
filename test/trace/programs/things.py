# Every kind of object a program makes itself, among them those that would notice if anybody asked them something.
import abc
import array
import collections
import dataclasses
import enum
import functools
import heapq
import re
import typing
import weakref

asked = []


class Watched:
    """Notes whatever is asked of it."""

    def __init__(self):
        object.__setattr__(self, "secret", 42)

    def __getattribute__(self, name):
        asked.append(name)
        return object.__getattribute__(self, name)

    def __repr__(self):
        asked.append("repr")
        return "watched"

    def __len__(self):
        asked.append("len")
        return 3

    def __iter__(self):
        asked.append("iter")
        return iter(())

    def __bool__(self):
        asked.append("bool")
        return True

    def __eq__(self, other):
        asked.append("eq")
        return self is other

    def __hash__(self):
        asked.append("hash")
        return 1


class Pretends:
    """Says it is a class."""

    @property
    def __class__(self):
        asked.append("class")
        return type

    @property
    def __name__(self):
        asked.append("name")
        return "x"


class Nosy(type):
    def __getattribute__(cls, name):
        if not name.startswith("__"):
            asked.append("type " + name)
        return super().__getattribute__(name)

    def __instancecheck__(cls, x):
        asked.append("instancecheck")
        return False


class Odd(metaclass=Nosy):
    shared = []

    def __init__(self):
        self.x = 1


class Texts(str):
    def __repr__(self):
        asked.append("text")
        return "?"

    def __len__(self):
        asked.append("text len")
        return 0


class Many(list):
    def __iter__(self):
        asked.append("many")
        return iter([])

    def __len__(self):
        asked.append("many len")
        return 0

    def __getitem__(self, i):
        asked.append("many item")
        return None


class Table(dict):
    def items(self):
        asked.append("items")
        return []

    def __missing__(self, key):
        return key * 2


class Number(int):
    def __repr__(self):
        asked.append("number")
        return "n"


class Shape(abc.ABC):
    count = 0
    __slots__ = ("name", "__hidden")

    def __init__(self, name):
        self.name = name
        self.__hidden = [name]
        Shape.count += 1

    @abc.abstractmethod
    def area(self): ...


class Square(Shape):
    __slots__ = ("side", "__dict__")

    def __init__(self, side):
        super().__init__("square")
        self.side = side

    def area(self):
        return self.side**2

    @functools.cached_property
    def double(self):
        return self.side * 2


@dataclasses.dataclass(frozen=True, slots=True, order=True)
class Point:
    x: int
    y: int = 0
    near: list["Point"] = dataclasses.field(default_factory=list, compare=False)


class Node:
    def __init__(self, value, parent=None):
        self.value, self.parent, self.children = value, parent, []
        if parent:
            parent.children.append(self)


class Color(enum.IntFlag):
    RED = 1
    GREEN = 2
    BOTH = 3


class Mood(enum.StrEnum):
    GOOD = enum.auto()


class Move(typing.NamedTuple):
    at: Point
    by: int = 1


class Failure(Exception):
    def __init__(self, what, code):
        super().__init__(what)
        self.code = code

    def __str__(self):
        asked.append("str")
        return "failure"


class Lasting:
    def __get__(self, x, t):
        asked.append("descriptor")
        return 1


class Holder:
    field = Lasting()

    def __init__(self):
        self.__dict__["field"] = "own"


def quiet():
    w, p, o = Watched(), Pretends(), Odd()
    t, m, d, n = Texts("text"), Many([1, 2]), Table(a=1), Number(7)
    h = Holder()
    held = {"w": w, 1: [p, o], (2, 3): h}
    try:
        raise Failure("bad", 7)
    except Failure as e:
        kept = e
        code = e.code
    asked_so_far = list(asked)
    return asked_so_far, held is not None, t is m, d is n, kept is code


def shapes():
    s = Square(3)
    s.color = "red"
    twice = s.double
    area = s.area()
    a, b = Point(1, 2), Point(1)
    a.near.append(b)
    far = max(a, b)
    move = Move(a)
    root = Node("root")
    leaf = Node("leaf", Node("mid", root))
    color, mood = Color.RED | Color.GREEN, Mood.GOOD
    some = Color(0)
    return area, twice, far is a, move.by, leaf.parent.parent is root, color, mood, some


def containers():
    count = collections.Counter("abca")
    groups = collections.defaultdict(list)
    for word in ("ant", "bee", "ape"):
        groups[word[0]].append(word)
    order = collections.OrderedDict(b=1, a=2)
    order.move_to_end("b")
    ring = collections.deque([1, 2, 3], maxlen=3)
    ring.append(4)
    ring.rotate(1)
    chain = collections.ChainMap({"x": 1}, {"y": 2})
    heap = [5, 3, 8]
    heapq.heapify(heap)
    least = heapq.heappop(heap)
    small = array.array("d", [0.5, 1.5])
    raw = bytearray(b"abc")
    raw[0] = 65
    view = memoryview(raw)
    view[1] = 66
    frozen = frozenset({1, 2})
    nested = {"list": [1, [2, {"deep": (3, {4})}]]}
    nested["list"][1][1]["deep"][1].add(5)
    same = [[0] * 2] * 3
    same[0][0] = 1
    real = [[0] * 2 for _ in range(3)]
    real[0][0] = 1
    big = list(range(1000))
    big[999] = -1
    long = "x" * 1000 + "end"
    keys = nested.keys()
    walk = iter(heap)
    next(walk)
    found = re.search(r"(\w)(\d)", "a1")
    whole, part = found.group(0), found[1]
    circle = []
    circle.append({"back": circle})
    odd = ["it's", 'say "x"', "tab\t", "caf\u00e9", "\u200b", "\x85", "\U0001f600", "\ud800", "a\\b", "\x00"]
    floats = [0.1 + 0.2, 1e16, 1e-7, -0.0, float("nan"), float("-inf"), 1e22, 123456789012345680.0]
    ints = [2**53, 2**53 + 1, -(2**64), 10**30, True, 0x7FFFFFFFFFFFFFFF]
    other = [3 + 0j, -1j, b"\xff\n'", range(1, 9, 2), slice(1, None), ..., NotImplemented]
    return count, groups, order, ring, chain, least, small, raw, frozen, same, real, len(long), keys, whole, part, odd, floats, ints, other


def reuse():
    for i in range(3):
        thing = Node(i)
        ref = weakref.ref(thing)
        thing = None
        gone = ref() is None
    for i in range(3):
        row = [i]
        row = None
    kinds = []
    x = [1]
    kinds.append(id(x))
    x = None
    x = {1: 2}
    x = (1, 2)
    x = "text"
    return gone


class Lazy:
    made = 0

    @property
    def value(self):
        Lazy.made += 1
        raise RuntimeError("not to be run")


lazy = Lazy()
print(quiet())
print([str(x) for x in shapes()])
print(len(containers()), reuse(), Lazy.made)
