from collections.abc import Callable


def read_exactly(read: Callable[[int], bytes], n: int) -> bytes:
    """
    read: gives 1 to n bytes, b"" at the end, or raises an InterruptedError
    returns: the next n bytes, or fewer if the input ends before
    """
    ...


class Reader:
    """Reads ahead into a buffer, so that read is called rarely."""

    def __init__(self, read: Callable[[int], bytes], size: int = 8192) -> None:
        """size: for how many bytes read is asked each time"""
        ...

    def exactly(self, n: int) -> bytes:
        """returns: the next n bytes, or fewer if the input ends before"""
        ...

    def line(self, limit: int = 8192) -> bytes:
        """returns: the bytes up to and with the next newline, at most limit"""
        ...
