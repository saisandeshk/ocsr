# Every way a Python program moves: generators, coroutines, exceptions, closures, threads and what runs on one line.
import asyncio
import contextlib
import functools
import itertools
import threading


def numbers(most):
    """A generator that is sent to, thrown into and closed."""
    total = 0
    try:
        for i in range(most):
            got = yield i
            if got:
                total += got
    except KeyError as e:
        yield str(e)
    finally:
        total = -1


def outer(n):
    got = yield from numbers(n)
    yield got


def generators():
    g = numbers(3)
    first = next(g)
    second = g.send(10)
    thrown = g.throw(KeyError("k"))
    rest = list(g)
    h = numbers(5)
    next(h)
    h.close()
    chain = [x for x in outer(2)]
    lazy = (x * x for x in range(3))
    squares = sum(lazy)
    pairs = list(zip(numbers(2), "ab"))
    return first, second, thrown, rest, chain, squares, pairs


def fails(how):
    if how == 0:
        raise ValueError("no", 1)
    if how == 1:
        return [][how]
    if how == 2:
        return {}["key"]
    try:
        fails(how - 2)
    except IndexError as e:
        raise RuntimeError("again") from e


def exceptions():
    seen = []
    for how in range(4):
        try:
            fails(how)
        except (ValueError, IndexError) as e:
            seen.append(type(e).__name__)
        except Exception as e:
            cause = e.__cause__
            seen.append(e.args[0])
        else:
            seen.append("none")
        finally:
            seen.append(how)
    with contextlib.suppress(ZeroDivisionError):
        1 / 0
    try:
        raise ExceptionGroup("two", [ValueError(1), TypeError(2)])
    except* ValueError as group:
        inner = group.exceptions
    except* TypeError:
        pass
    return seen


def changes_its_mind():
    try:
        return "one"
    finally:
        return "two"  # noqa


@contextlib.contextmanager
def opened(name, log):
    log.append("open " + name)
    try:
        yield name.upper()
    finally:
        log.append("close " + name)


class Guard:
    def __init__(self, log):
        self.log = log

    def __enter__(self):
        self.log.append("in")
        return self

    def __exit__(self, kind, value, trace):
        self.log.append(kind and kind.__name__)
        return True


def managers():
    log = []
    with opened("a", log) as a, opened("b", log) as b:
        both = a + b
    with Guard(log) as g:
        raise OSError(2, "missing")
    return log, both, g.log is log


def counter():
    count = 0
    calls = []

    def up(by=1, *, twice=False):
        nonlocal count
        count += by * (2 if twice else 1)
        calls.append(count)
        return count

    def down():
        nonlocal count
        count -= 1

    return up, down, lambda: count


def closures():
    up, down, now = counter()
    up()
    up(5, twice=True)
    down()
    made = [lambda x, i=i: x + i for i in range(3)]
    late = [lambda: i for i in range(3)]
    return now(), [f(1) for f in made], [f() for f in late]


def loud(f):
    @functools.wraps(f)
    def inside(*args, **named):
        result = f(*args, **named)
        return result + 1

    return inside


@loud
@functools.lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def even(n):
    return n == 0 or odd(n - 1)


def odd(n):
    return n != 0 and even(n - 1)


async def fetch(name, times):
    got = []
    for i in range(times):
        await asyncio.sleep(0)
        got.append(f"{name}{i}")
    return got


async def ticks(n):
    for i in range(n):
        yield i
        await asyncio.sleep(0)


class Room:
    async def __aenter__(self):
        await asyncio.sleep(0)
        return "room"

    async def __aexit__(self, *what):
        return False


async def together():
    a, b = await asyncio.gather(fetch("a", 2), fetch("b", 1))
    task = asyncio.create_task(fetch("c", 1))
    async with Room() as room:
        seen = [i async for i in ticks(2)]
    c = await task
    try:
        async with asyncio.timeout(0.001):
            await asyncio.sleep(1)
    except TimeoutError:
        late = True
    return a + b + c, room, seen, late


total = 0


def adds(n):
    global total
    for _ in range(n):
        total += 1


def threads():
    all = [threading.Thread(target=adds, args=(3,)) for _ in range(2)]
    for t in all:
        t.start()
    for t in all:
        t.join()
    return total


def names():
    x = 1
    y = x if (z := x + 1) else 0
    del x
    first, *rest = "abcd"
    (a, b), c = (1, 2), 3
    for i, (k, v) in enumerate({"p": 1, "q": 2}.items()):
        if v == 2:
            break
    else:
        never = True
    while (n := next(iter([5]))) and i < 3: i += 1; last = n
    match {"kind": "circle", "r": 2}:
        case {"kind": "square"}:
            area = 1
        case {"kind": "circle", "r": r} if r > 1:
            area = 3 * r * r
    exec("made = 1", scope := {})
    grid = [[r * c for c in range(3)] for r in range(2)]
    flat = [v for row in grid for v in row if v]
    groups = {k: list(g) for k, g in itertools.groupby("aabbb")}
    return y, z, first, rest, a, b, c, area, scope["made"], flat, groups, last


def deep(n):
    here = [n]
    return here if n == 0 else deep(n - 1) + here


for f in (generators, exceptions, changes_its_mind, managers, closures, names, threads):
    result = f()
    print(f.__name__, result)
print(fib(5), even(5), len(deep(20)))
print(asyncio.run(together()))
