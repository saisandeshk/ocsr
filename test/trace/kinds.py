# Every kind of value Python programs hold every day. see("x") prints "@x=repr(x)"; the recording must show the same.
import collections
import datetime
import enum
import weakref
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import PurePosixPath


class Color(enum.Enum):
    RED = 1
    BLUE = "b"


@dataclass
class Point:
    x: int
    y: float = 2.5
    tags: list = field(default_factory=list)


class Slotted:
    __slots__ = ("left", "key")

    def __init__(self, key):
        self.key = key


class Loud:
    """Asking it anything is an accident waiting to happen."""

    def __init__(self):
        self.quiet = 5

    def __repr__(self):
        raise RuntimeError("the recorder must not call this")

    def __eq__(self, other):
        raise RuntimeError("nor this")

    __hash__ = object.__hash__

    @property
    def trap(self):
        raise RuntimeError("nor that")


Pair = collections.namedtuple("Pair", "first second")
total = 7


def values(flag, *rest, **named):
    small, large, less = 42, 2**80, -(2**60)
    half, tiny, third, huge, nan = 0.5, 1e-300, 1 / 3, float("inf"), float("nan")
    text, tricky, empty = "plain", 'it\'s "both"\n\t\\', ""
    raw, nothing, yes, z = b"\x00abc", None, True, 3 - 4j
    print(f"@small={small!r}\n@large={large!r}\n@less={less!r}\n@half={half!r}\n@tiny={tiny!r}\n@third={third!r}\n@huge={huge!r}\n@nan={nan!r}\n@text={text!r}\n@tricky={tricky!r}\n@empty={empty!r}\n@raw={raw!r}\n@nothing={nothing!r}\n@yes={yes!r}\n@z={z!r}\n@flag={flag!r}\n@rest={rest!r}\n@named={named!r}")
    nums, one, nested, table = [3, 1, 2], (1,), [[1], [2, 3]], {"a": 1, 2: "b", (3, 4): None}
    alone, queue, count = {5}, collections.deque([1, 2]), collections.Counter("aab")
    print(f"@nums={nums!r}\n@one={one!r}\n@nested={nested!r}\n@nested[1][1]={nested[1][1]!r}\n@table={table!r}\n@alone={alone!r}")
    nums.append(nums[0])
    nested[0].append(9)
    table["a"] += 10
    print(f"@nums={nums!r}\n@nested={nested!r}\n@table={table!r}\n@queue[1]={queue[1]!r}\n@count['a']={count['a']!r}")
    when, money, where, color = datetime.date(2026, 1, 2), Decimal("1.10"), PurePosixPath("/tmp/x"), Color.BLUE
    print(f"@when={when!r}\n@money={money!r}\n@where={where!r}\n@color=Color.BLUE")
    p, s, loud, pair = Point(1), Slotted("k"), Loud(), Pair(1, "two")
    p.tags.append(p.x)
    s.left = p
    print(f"@p={p!r}\n@s.key={s.key!r}\n@s.left.y={s.left.y!r}\n@loud.quiet=5\n@pair={pair!r}\n@pair.second={pair.second!r}")
    loop = [1]
    loop.append(loop)
    print("@loop[0]=1")
    return nums


def closures():
    n = 10

    def add(k):
        nonlocal n
        n += k
        return n

    plus = add
    plus(5)
    print(f"@plus.n={n!r}")
    return add


values(False, 1, "two", key=3.5)
closures()(1)
total += 1
print(f"@total={total!r}")

# Whoever keeps an object alive, or asks it questions, changes what is printed here.
log = []


class Mortal:
    def __init__(self, name):
        self.name = name

    def __del__(self):
        log.append(self.name)
        print("gone:", self.name)


def lives():
    a = Mortal("a")
    ghost = weakref.ref(a)
    a = Mortal("b")
    print("after a:", log, ghost() is None)
    del a
    print("after b:", log)
    held = [Mortal("c")]
    held.clear()
    print("after c:", log)


lives()
