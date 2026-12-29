def successor(n: frozenset) -> frozenset:
    """The next number: all members of n, and n itself."""
    return n | {n}


def before(n: frozenset) -> frozenset:
    """The number before n. A ValueError for ZERO."""
    if n == ZERO:
        raise ValueError("no number comes before zero")
    return ZERO.union(*n)


def less(m: frozenset, n: frozenset) -> bool:
    """Whether m is smaller than n."""
    return m in n


def plus(m: frozenset, n: frozenset) -> frozenset:
    """The sum of two numbers."""
    return m if n == ZERO else successor(plus(m, before(n)))


def times(m: frozenset, n: frozenset) -> frozenset:
    """The product of two numbers."""
    return ZERO if n == ZERO else plus(times(m, before(n)), m)


# Ready to use:

ZERO: frozenset = frozenset()


def show(n: frozenset) -> str:
    """The set, written with its brackets, short members first."""
    return "{" + ", ".join(sorted(map(show, n), key=len)) + "}"
