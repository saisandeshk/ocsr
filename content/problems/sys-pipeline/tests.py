import pytest

from _load import load_solution

mod = load_solution(__file__)
File, Table, pipeline = mod.File, mod.Table, mod.pipeline


def new_shell(limit=1024, extra=()):
    shell = Table(limit)
    for name in ("in", "out", "err", *extra):
        shell.open(File(name))
    return shell


def names(table):
    return {fd: file.name for fd, file in table.files.items()}


def test_open_takes_the_lowest_free_number():
    table = Table()
    files = [File(c) for c in "abcd"]
    assert [table.open(f) for f in files[:3]] == [0, 1, 2]
    table.close(1)
    assert files[1].refs == 0
    assert table.open(files[3]) == 1
    assert names(table) == {0: "a", 1: "d", 2: "c"}


def test_the_limit_and_closed_numbers_give_an_error():
    table = Table(limit=2)
    table.open(File("a"))
    table.open(File("b"))
    late = File("c")
    with pytest.raises(OSError):
        table.open(late)
    assert late.refs == 0
    table.close(0)
    for wrong in (lambda: table.close(0), lambda: table.dup2(0, 1)):
        with pytest.raises(OSError):
            wrong()
    assert names(table) == {1: "b"}


def test_dup2_closes_the_target_and_keeps_the_source():
    table = Table()
    a, b = File("a"), File("b")
    table.open(a)
    table.open(b)
    table.dup2(0, 1)
    assert (a.refs, b.refs) == (2, 0)
    table.dup2(0, 7)
    table.dup2(7, 7)
    assert names(table) == {0: "a", 1: "a", 7: "a"} and a.refs == 3
    table.close(0)
    assert a.refs == 2


def test_a_child_has_its_own_table_of_the_same_files():
    parent = Table()
    a = File("a")
    parent.open(a)
    child = parent.fork()
    assert a.refs == 2
    child.close(0)
    child.open(File("b"))
    assert names(parent) == {0: "a"} and names(child) == {0: "b"}
    assert a.refs == 1


def test_a_single_program_gets_what_the_shell_has():
    shell = new_shell()
    (only,) = pipeline(shell, 1)
    assert names(only) == names(shell) == {0: "in", 1: "out", 2: "err"}


def test_two_programs_share_one_pipe():
    left, right = pipeline(new_shell(), 2)
    assert names(left) == {0: "in", 1: "pipe 0 write", 2: "err"}
    assert names(right) == {0: "pipe 0 read", 1: "out", 2: "err"}


def test_every_end_of_every_pipe_has_exactly_one_owner():
    for n in (2, 3, 7):
        shell = new_shell()
        programs = pipeline(shell, n)
        assert len(programs) == n
        for i, (left, right) in enumerate(zip(programs, programs[1:])):
            assert left.files[1].name == f"pipe {i} write"
            assert right.files[0].name == f"pipe {i} read"
            assert left.files[1].refs == right.files[0].refs == 1
        assert all(sorted(p.files) == [0, 1, 2] for p in programs)
        assert [shell.files[fd].refs for fd in range(3)] == [2, 2, n + 1]


def test_the_shell_keeps_its_table_and_other_files():
    shell = new_shell(extra=("log", "script"))
    shell.close(3)
    before = dict(shell.files)
    programs = pipeline(shell, 4)
    assert shell.files == before
    assert all(p.files[4] is before[4] and len(p.files) == 4 for p in programs)
    assert before[4].refs == 5


def test_a_long_line_fits_into_a_small_table():
    programs = pipeline(new_shell(limit=6), 100)
    assert len(programs) == 100
    assert names(programs[99]) == {0: "pipe 98 read", 1: "out", 2: "err"}
