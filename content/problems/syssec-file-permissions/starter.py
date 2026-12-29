from typing import NamedTuple


def allowed(user: "User", node: "Node", want: str) -> bool:
    """Whether the user has all of these rights, some of "rwx", on a node."""
    ...


def blocked_at(
    user: "User", path: str, want: str, tree: "dict[str, Node]"
) -> str | None:
    """The first path on the way from the root at which a right is missing,
    or None if the user gets what they want."""
    ...


def may_delete(user: "User", path: str, tree: "dict[str, Node]") -> bool:
    """Whether the user may take this file out of its directory."""
    ...


# Ready to use:


class User(NamedTuple):
    """Somebody, and the groups in which they are."""

    name: str
    groups: set[str]


class Node(NamedTuple):
    """A file or a directory: whose it is, and who may do what."""

    owner: str
    group: str
    mode: int
