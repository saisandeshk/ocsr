import copy

from _load import load_solution

writes = load_solution(__file__).writes
FLUSH, EXIT, QUIT, FORK = ("flush",), ("exit",), ("_exit",), ("fork", [])


def say(text):
    return ("print", text)


def test_without_a_buffer_each_print_is_a_call():
    assert writes([say("a"), say(""), say("b\nc")], "none") == ["a", "b\nc"]
    assert writes([], "none") == []


def test_a_full_buffer_waits_until_the_end():
    program = [say("a\n"), say("b\n"), say("c")]
    assert writes(program, "full") == ["a\nb\nc"]
    assert writes([*program, FLUSH, FLUSH, say("d")], "full") == ["a\nb\nc", "d"]


def test_lines_are_written_when_they_are_complete():
    program = [say("a"), say("b"), say("c\nd\ne"), say("f"), say("\n"), say("g")]
    assert writes(program, "line") == ["abc\nd\n", "ef\n", "g"]
    assert writes(program, "line", size=2) == ["abc\nd\n", "ef\n", "g"]


def test_a_small_buffer_is_written_whenever_it_is_full():
    assert writes([say("abcdefghij"), say("k")], "full", size=4) == [
        "abcd",
        "efgh",
        "ijk",
    ]
    assert writes([say("ab"), say("cd")], "full", size=4) == ["abcd"]
    # It is written as soon as it is full, and not at the end.
    assert writes([say("ab"), say("cd"), QUIT], "full", size=4) == ["abcd"]
    assert writes([say("ab"), say("cde"), say("fg")], "full", size=3) == [
        "abc",
        "def",
        "g",
    ]


def test_text_from_before_a_fork_is_written_by_both():
    program = [say("start "), FORK, say("work ")]
    assert writes(program, "full") == ["start work ", "start work "]
    assert writes(program, "none") == ["start ", "work ", "work "]
    assert writes([say("start "), FLUSH, FORK, say("x")], "full") == [
        "start ",
        "x",
        "x",
    ]


def test_the_child_runs_first_and_then_goes_on_like_the_parent():
    program = [("fork", [say("child ")]), say("both "), FLUSH, say("end")]
    assert writes(program, "full") == ["child both ", "end", "both ", "end"]


def test_exit_writes_the_buffer_and_the_other_exit_forgets_it():
    child = [say("child\n")]
    program = [say("a"), ("fork", [*child, EXIT, say("never")]), say("b")]
    assert writes(program, "full") == ["achild\n", "ab"]
    program = [say("a"), ("fork", [*child, QUIT, say("never")]), say("b")]
    assert writes(program, "full") == ["ab"]
    assert writes(program, "line") == ["achild\n", "ab"]
    assert writes([say("x"), QUIT], "full") == []


def test_forks_inside_a_child_and_in_a_row():
    inner = ("fork", [say("2"), EXIT])
    program = [say("0"), ("fork", [say("1"), inner, EXIT]), say("3")]
    assert writes(program, "full") == ["012", "01", "03"]
    assert writes([say("x"), *[FORK] * 6], "full") == ["x"] * 64
    assert writes([say("x\n"), *[FORK] * 6], "line") == ["x\n"]


def test_the_program_is_not_changed():
    program = [say("a"), ("fork", [say("b"), FORK]), say("c")]
    before = copy.deepcopy(program)
    first = writes(program, "full")
    assert writes(program, "full") == first
    assert program == before
