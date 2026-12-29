def successor(n: frozenset) -> frozenset:
    """The next number: all members of n, and n itself."""
    ...


def before(n: frozenset) -> frozenset:
    """The number before n. A ValueError for ZERO."""
    ...


def less(m: frozenset, n: frozenset) -> bool:
    """Whether m is smaller than n."""
    ...


def plus(m: frozenset, n: frozenset) -> frozenset:
    """The sum of two numbers."""
    ...


def times(m: frozenset, n: frozenset) -> frozenset:
    """The product of two numbers."""
    ...


# Ready to use:

ZERO: frozenset = frozenset()


def show(n: frozenset) -> str:
    """The set, written with its brackets, short members first."""
    return "{" + ", ".join(sorted(map(show, n), key=len)) + "}"
