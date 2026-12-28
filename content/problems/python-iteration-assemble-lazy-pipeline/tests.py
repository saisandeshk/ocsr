import io
import itertools

from _load import load_solution

_module = load_solution(__file__)
records = _module.records
top_errors = _module.top_errors


def test_a_line_has_three_parts():
    assert list(records(["ERROR database gone"])) == [("ERROR", "database", "gone")]


def test_the_message_keeps_its_blanks():
    assert list(records(["ERROR db  lost  after 30 s\n"])) == [
        ("ERROR", "db", "lost  after 30 s")
    ]


def test_any_number_of_blanks_between_the_parts():
    assert list(records(["  INFO    web\tserved it "])) == [
        ("INFO", "web", "served it")
    ]


def test_bad_lines_are_passed_over():
    assert list(records(["", "\n", "ERROR", "ERROR web", "ERROR web x", "   "])) == [
        ("ERROR", "web", "x")
    ]


def test_records_come_one_by_one():
    endless = (f"INFO web request {n}\n" for n in itertools.count())
    got = records(endless)
    assert next(got) == ("INFO", "web", "request 0") and next(got) == (
        "INFO",
        "web",
        "request 1",
    )


def test_only_errors_are_counted():
    lines = [
        "ERROR a x",
        "INFO b x",
        "ERROR a x",
        "WARNING a x",
        "ERROR c x",
        "error c x",
    ]
    assert top_errors(lines, 5) == [("a", 2), ("c", 1)]


def test_equally_frequent_ones_go_by_the_alphabet():
    lines = [
        "ERROR web x",
        "ERROR disk x",
        "ERROR api x",
        "ERROR web x",
        "ERROR disk x",
    ]
    assert top_errors(lines, 3) == [("disk", 2), ("web", 2), ("api", 1)]
    assert top_errors(lines, 1) == [("disk", 2)]


def test_the_word_error_in_a_message_does_not_count():
    assert top_errors(["INFO web ERROR in the form", "ERROR db x"], 3) == [("db", 1)]


def test_an_open_file_goes_in_as_it_is():
    assert top_errors(io.StringIO("ERROR db one\n\nERROR db two\n"), 2) == [("db", 2)]


def test_a_log_without_errors():
    assert top_errors(["INFO web x"], 3) == [] and top_errors([], 3) == []


def test_a_long_log_leaves_nothing_in_memory():
    import tracemalloc

    lines = (f"ERROR module{n % 5} {'x' * 200} {n}\n" for n in range(20000))
    tracemalloc.start()
    top_errors(lines, 3)
    _, most = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert most < 200_000, (
        f"{most:,} bytes were held at once, and all lines together have about 4 million"
    )
