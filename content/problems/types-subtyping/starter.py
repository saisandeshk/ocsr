Type = str | dict | tuple


def is_subtype(a: Type, b: Type) -> bool:
    """Whether a value of the type a can be used wherever a b is expected."""
    ...


def join(a: Type, b: Type) -> Type:
    """The smallest type that has both a and b as subtypes."""
    ...


def meet(a: Type, b: Type) -> Type:
    """The largest type that is a subtype of both a and b."""
    ...
