from pathlib import PurePosixPath
from typing import NamedTuple


def allowed(user: "User", node: "Node", want: str) -> bool:
    """Whether the user has all of these rights, some of "rwx", on a node."""
    if user.name == "root":
        return True
    if user.name == node.owner:
        has = node.mode >> 6
    elif node.group in user.groups:
        has = node.mode >> 3
    else:
        has = node.mode
    return all(has & {"r": 4, "w": 2, "x": 1}[right] for right in want)


def blocked_at(
    user: "User", path: str, want: str, tree: "dict[str, Node]"
) -> str | None:
    """The first path on the way from the root at which a right is missing,
    or None if the user gets what they want."""
    for above in reversed(PurePosixPath(path).parents):
        if not allowed(user, tree[str(above)], "x"):
            return str(above)
    return None if allowed(user, tree[path], want) else path


def may_delete(user: "User", path: str, tree: "dict[str, Node]") -> bool:
    """Whether the user may take this file out of its directory."""
    parent = str(PurePosixPath(path).parent)
    folder = tree[parent]
    if folder.mode & 0o1000 and user.name not in (
        "root",
        folder.owner,
        tree[path].owner,
    ):
        return False
    return blocked_at(user, parent, "wx", tree) is None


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
