import pytest
from _load import load_solution

write_safely = load_solution(__file__).write_safely


def names(folder):
    return sorted(f.name for f in folder.iterdir())


def breaks(error):
    yield "half of "
    raise error


def test_a_new_file(tmp_path):
    file = tmp_path / "a.txt"
    assert write_safely(file, ["one ", "two"]) == 7
    assert file.read_text() == "one two" and names(tmp_path) == ["a.txt"]


def test_an_old_file_is_replaced(tmp_path):
    file = tmp_path / "a.txt"
    file.write_text("a much longer text than the new one")
    write_safely(file, ["short"])
    assert file.read_text() == "short" and names(tmp_path) == ["a.txt"]


def test_after_an_error_the_old_file_is_still_there(tmp_path):
    file = tmp_path / "a.txt"
    file.write_text("old")
    with pytest.raises(OSError, match="no space"):
        write_safely(file, breaks(OSError("no space")))
    assert file.read_text() == "old" and names(tmp_path) == ["a.txt"]


def test_after_an_error_there_is_no_new_file(tmp_path):
    with pytest.raises(ZeroDivisionError):
        write_safely(tmp_path / "a.txt", breaks(ZeroDivisionError()))
    assert names(tmp_path) == []


def test_after_a_ctrl_c_it_is_tidy_as_well(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        write_safely(tmp_path / "a.txt", breaks(KeyboardInterrupt()))
    assert names(tmp_path) == []


def test_until_the_end_everybody_sees_the_old_file(tmp_path):
    file, seen = tmp_path / "a.txt", []
    file.write_text("old")

    def pieces():
        for piece in ("new ", "text"):
            seen.append(file.read_text())
            yield piece

    write_safely(file, pieces())
    assert seen == ["old", "old"] and file.read_text() == "new text"


def test_the_pieces_are_written_as_they_come(tmp_path):
    def pieces():
        for i in range(40):
            yield "x" * 10_000
            if i == 20:
                # By now most of it is in the temporary file, and not in a list.
                assert sum(f.stat().st_size for f in tmp_path.iterdir()) > 100_000

    assert write_safely(tmp_path / "a.txt", pieces()) == 400_000


def test_other_files_in_the_folder_stay(tmp_path):
    (tmp_path / "b.txt").write_text("mine")
    with pytest.raises(ValueError):
        write_safely(tmp_path / "a.txt", breaks(ValueError()))
    assert names(tmp_path) == ["b.txt"] and (tmp_path / "b.txt").read_text() == "mine"


def test_a_folder_that_does_not_exist(tmp_path):
    with pytest.raises(FileNotFoundError):
        write_safely(tmp_path / "nowhere" / "a.txt", ["x"])


def test_nothing_makes_an_empty_file(tmp_path):
    assert (
        write_safely(tmp_path / "a.txt", []) == 0
        and (tmp_path / "a.txt").read_text() == ""
    )


def test_letters_beyond_ascii(tmp_path):
    file = tmp_path / "a.txt"
    assert (
        write_safely(file, ["größe ", "→"]) == 7
        and file.read_text(encoding="utf-8") == "größe →"
    )
