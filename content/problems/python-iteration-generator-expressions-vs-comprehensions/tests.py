import gc
import weakref

from _load import load_solution

_module = load_solution(__file__)
total_length = _module.total_length
has_long_line = _module.has_long_line
first_with = _module.first_with

LINES = ["load the data", "error: no such file", "", "error: disk full"]


class File:
    """Lines that can be walked through once. Counts how many were taken."""

    def __init__(self, lines):
        self.lines, self.taken = iter(lines), 0

    def __iter__(self):
        return self

    def __next__(self):
        line = next(self.lines)
        self.taken += 1
        return line


def test_the_length_of_all_lines():
    assert total_length(LINES) == 13 + 19 + 0 + 16
    assert total_length(File(LINES)) == 48 and total_length([]) == 0


def test_a_line_that_is_too_long():
    assert has_long_line(LINES, 18) is True and has_long_line(LINES, 19) is False
    assert has_long_line([], 0) is False and has_long_line([""], 0) is False


def test_the_search_for_a_long_line_ends_at_the_first():
    file = File(["short", "a long line", "another long line", "short"])
    assert has_long_line(file, 6) and file.taken == 2


def test_the_first_line_with_a_word():
    assert (
        first_with(LINES, "error") == "error: no such file"
        and first_with(LINES, "disk") == "error: disk full"
    )


def test_no_line_has_the_word():
    assert first_with(LINES, "warning") is None and first_with([], "x") is None


def test_the_search_for_a_word_ends_at_the_first():
    file = File(LINES)
    first_with(file, "error")
    assert file.taken == 2 and next(file) == ""


def test_an_empty_line_can_be_the_answer():
    assert first_with(["", "a"], "") == ""


def test_never_more_than_one_line_at_a_time():
    class Line(str):
        """A text that one can keep an eye on."""

    alive = weakref.WeakSet()
    most = 0

    def file():
        nonlocal most
        for i in range(50):
            line = Line(f"line {i}")
            alive.add(line)
            gc.collect(0)
            most = max(most, len(alive))
            yield line
            del line

    total_length(file())
    has_long_line(file(), 100)
    first_with(file(), "nothing")
    assert most <= 3
