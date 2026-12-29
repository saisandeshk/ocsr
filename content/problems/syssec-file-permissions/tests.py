from _load import load_solution

mod = load_solution(__file__)
allowed, blocked_at, may_delete = mod.allowed, mod.blocked_at, mod.may_delete
User, Node = mod.User, mod.Node

ADA, BO = User("ada", {"staff", "press"}), User("bo", {"staff"})
CY, ROOT = User("cy", set()), User("root", {"root"})


def tree(**modes):
    """/a/b/f, where /a and /a/b belong to Ada and staff, and f to Bo and press."""
    return {
        "/": Node("root", "root", modes.get("top", 0o755)),
        "/a": Node("ada", "staff", modes.get("a", 0o755)),
        "/a/b": Node("ada", "staff", modes.get("b", 0o755)),
        "/a/b/f": Node("bo", "press", modes.get("f", 0o644)),
    }


def test_each_group_of_bits_is_for_somebody_else():
    node = Node("ada", "staff", 0o421)
    for user, right in ((ADA, "r"), (BO, "w"), (CY, "x")):
        assert [allowed(user, node, w) for w in "rwx"] == [w == right for w in "rwx"]


def test_all_the_rights_are_needed():
    node = Node("ada", "staff", 0o640)
    assert allowed(ADA, node, "rw") and allowed(ADA, node, "wr")
    assert not allowed(ADA, node, "rwx") and not allowed(BO, node, "rw")
    assert allowed(CY, node, "") and not allowed(CY, node, "r")


def test_the_owner_gets_nothing_from_the_other_bits():
    node = Node("ada", "staff", 0o077)
    assert not allowed(ADA, node, "r") and allowed(BO, node, "rwx")


def test_a_member_gets_nothing_from_the_last_bits():
    node = Node("ada", "staff", 0o707)
    assert not allowed(BO, node, "r") and allowed(CY, node, "rwx")


def test_the_bits_in_front_give_no_rights():
    assert not allowed(CY, Node("ada", "staff", 0o7000), "r")
    assert not allowed(ADA, Node("ada", "staff", 0o7000), "x")


def test_root_may_do_everything():
    closed = tree(top=0, a=0, b=0o1000, f=0)
    assert allowed(ROOT, closed["/a"], "rwx")
    assert blocked_at(ROOT, "/a/b/f", "rwx", closed) is None
    assert may_delete(ROOT, "/a/b/f", closed)


def test_the_whole_way_has_to_be_open():
    assert blocked_at(CY, "/a/b/f", "r", tree()) is None
    assert blocked_at(CY, "/a/b/f", "r", tree(f=0o777, b=0o750)) == "/a/b"
    assert blocked_at(CY, "/a/b/f", "r", tree(f=0o777, a=0o754, b=0o750)) == "/a"
    assert blocked_at(CY, "/a/b/f", "r", tree(top=0o750, a=0, f=0)) == "/"


def test_to_go_through_needs_no_right_to_read():
    dark = tree(top=0o711, a=0o711, b=0o711)
    assert blocked_at(CY, "/a/b/f", "r", dark) is None
    assert blocked_at(CY, "/a/b", "r", dark) == "/a/b"
    assert blocked_at(CY, "/a/b/f", "r", tree(b=0o744)) == "/a/b"


def test_the_path_itself_needs_what_is_wanted():
    assert blocked_at(CY, "/a/b/f", "rw", tree()) == "/a/b/f"
    assert blocked_at(BO, "/a/b/f", "rw", tree()) is None
    assert blocked_at(CY, "/", "rx", tree()) is None
    assert blocked_at(CY, "/", "w", tree()) == "/"
    assert blocked_at(CY, "/a/b/f", "", tree(f=0)) is None


def test_the_directory_decides_who_may_delete():
    assert may_delete(BO, "/a/b/f", tree(b=0o775, f=0))
    # Bo owns the file, and may not change the list in which it stands.
    assert not may_delete(BO, "/a/b/f", tree(b=0o755, f=0o777))
    assert not may_delete(CY, "/a/b/f", tree(b=0o775, f=0o777))


def test_deleting_needs_the_way_there_as_well():
    assert not may_delete(CY, "/a/b/f", tree(b=0o772))
    assert not may_delete(CY, "/a/b/f", tree(b=0o777, a=0o770))
    assert may_delete(CY, "/a/b/f", tree(b=0o773))


def test_a_sticky_directory_protects_the_files_of_others():
    shared = tree(b=0o1777)
    assert may_delete(BO, "/a/b/f", shared)  # the owner of the file
    assert may_delete(ADA, "/a/b/f", shared)  # the owner of the directory
    assert not may_delete(CY, "/a/b/f", shared)
    # The bit alone gives no rights.
    assert not may_delete(BO, "/a/b/f", tree(b=0o1755))
    # And only the directory of the file is asked for it.
    assert may_delete(CY, "/a/b/f", tree(a=0o1777, b=0o777))
