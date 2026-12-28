import pytest

from _load import load_solution

mod = load_solution(__file__)
without_ending, file_line, read_settings = (
    mod.without_ending,
    mod.file_line,
    mod.read_settings,
)


def test_only_the_ending_goes():
    assert (
        without_ending("python.ipynb", ".ipynb") == "python"
        and without_ending("basics.csv", ".csv") == "basics"
    )


def test_the_ending_goes_once_and_only_from_the_end():
    assert (
        without_ending("a.gz.gz", ".gz") == "a.gz"
        and without_ending("a.gz.txt", ".gz") == "a.gz.txt"
    )


def test_the_longest_ending_counts():
    for endings in (
        (".gz", ".tar.gz"),
        (".tar.gz", ".gz"),
        (".zip", ".gz", ".tar.gz", "gz"),
    ):
        assert without_ending("photos.tar.gz", *endings) == "photos"


def test_a_name_without_the_ending_or_with_nothing_else_stays():
    assert (
        without_ending("notes", ".txt") == "notes"
        and without_ending("notes") == "notes"
    )
    assert without_ending(".zip", ".zip") == ".zip"


def test_any_number_of_blanks_between_the_columns():
    assert file_line("7 2026-01-02 a.txt") == (7, "2026-01-02", "a.txt")
    assert file_line("\t 12 \t 2026-01-02     b.txt \n") == (12, "2026-01-02", "b.txt")


def test_blanks_inside_a_name_stay():
    assert file_line("5  2026-01-02   my  old   list.txt") == (
        5,
        "2026-01-02",
        "my  old   list.txt",
    )


def test_a_value_may_contain_the_sign():
    assert read_settings("a = 1\nurl=https://x.org/?q=1&r=2\n") == {
        "a": "1",
        "url": "https://x.org/?q=1&r=2",
    }


def test_comments_and_empty_lines_are_left_out():
    text = "\n# a = 1\n   \n   # b = 2\nc = 3 # not a comment\nempty =\nc = 4\n"
    assert read_settings(text) == {"c": "4", "empty": ""} and read_settings("") == {}


def test_the_error_says_which_line():
    with pytest.raises(ValueError, match="4"):
        read_settings("a = 1\n\n# fine\nbroken\nb = 2")
