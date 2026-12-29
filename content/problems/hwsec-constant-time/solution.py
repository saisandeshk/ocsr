import operator


def is_zero(x: "Secret") -> "Secret":
    """1 if x is 0, otherwise 0, for any number of 32 bits."""
    return ((x | (0 - x)) >> 31) ^ 1


def choose(bit: "Secret", a: "Secret | int", b: "Secret | int") -> "Secret":
    """a if the bit is 1, b if it is 0."""
    mask = 0 - bit
    return b ^ (mask & (a ^ b))


def same(a: "list[Secret]", b: "list[Secret]") -> "Secret":
    """1 if two lists of bytes, equally long, have the same content, otherwise 0."""
    differences = Secret(0)
    for x, y in zip(a, b, strict=True):
        differences |= x ^ y
    return is_zero(differences)


def look_up(table: "list[Secret | int]", index: "Secret") -> "Secret":
    """The entry of the table at a secret index."""
    found = Secret(0)
    for i, entry in enumerate(table):
        found = choose(is_zero(index ^ i), entry, found)
    return found


# Ready to use:


class Leak(Exception):
    """Something that can be seen from outside would depend on a secret."""


class Secret:
    """A number of 32 bits that one can compute with, and not look at."""

    trace: list[str] = []

    def __init__(self, value: int):
        self._value = value % 2**32

    def reveal(self) -> int:
        """The number itself, for whoever is allowed to know it."""
        Secret.trace.append("reveal")
        return self._value

    def _refuse(self, *_):
        raise Leak("a secret would decide what happens next")

    __bool__ = __index__ = __int__ = __hash__ = _refuse
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _refuse

    def __invert__(self) -> "Secret":
        return self ^ (2**32 - 1)


def _two_sided(name: str):
    """The methods for `secret + x` and `x + secret`, and the like."""

    def apply(x, y) -> Secret:
        Secret.trace.append(name)
        x, y = (v._value if isinstance(v, Secret) else v for v in (x, y))
        return Secret(getattr(operator, name)(x, y))

    return apply, lambda x, y: apply(y, x)


for _name in ("add", "sub", "mul", "and_", "or_", "xor"):
    _there, _back = _two_sided(_name)
    setattr(Secret, f"__{_name.strip('_')}__", _there)
    setattr(Secret, f"__r{_name.strip('_')}__", _back)


def _shift(name: str):
    """The method for a shift by a plain number of places."""

    def apply(x: Secret, places: int) -> Secret:
        if isinstance(places, Secret):
            raise Leak("the time of a shift can depend on how far it goes")
        Secret.trace.append(name)
        return Secret(getattr(operator, name)(x._value, places))

    return apply


Secret.__lshift__, Secret.__rshift__ = _shift("lshift"), _shift("rshift")
