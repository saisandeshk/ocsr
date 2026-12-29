class Kernel:
    """Keeps the capabilities of all processes. They only know the numbers of theirs."""

    def __init__(self):
        """A kernel without any capability."""
        ...

    def create(self, process: str, thing: object, rights: str) -> int:
        """Gives a process the first capability for a thing. Returns its number."""
        ...

    def use(self, process: str, number: int, right: str) -> object:
        """The thing behind a capability, if it allows this."""
        ...

    def grant(self, process: str, number: int, to: str, rights: str) -> int:
        """Gives another process a copy with these rights. Returns the number there."""
        ...

    def revoke(self, process: str, number: int) -> None:
        """Takes back all copies, and the copies of the copies."""
        ...

    def delete(self, process: str, number: int) -> None:
        """Gives up one capability. Its copies stay, below what it was copied from."""
        ...


# Ready to use:


class Denied(Exception):
    """The kernel says no."""
