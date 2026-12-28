import hashlib

import pytest

from _load import load_solution

save_checked = load_solution(__file__).save_checked


def sha(data):
    return hashlib.sha256(data).hexdigest()


def names(folder):
    return sorted(p.name for p in folder.iterdir())


def test_the_right_content_gets_its_name(tmp_path):
    save_checked([b"ab", b"", b"c"], tmp_path / "x.bin", sha(b"abc"))
    assert (tmp_path / "x.bin").read_bytes() == b"abc" and names(tmp_path) == ["x.bin"]


def test_a_wrong_content_leaves_nothing_behind(tmp_path):
    with pytest.raises(ValueError):
        save_checked([b"abd"], tmp_path / "x.bin", sha(b"abc"))
    assert names(tmp_path) == []


def test_an_older_file_survives_a_bad_download(tmp_path):
    (tmp_path / "x.bin").write_bytes(b"old")
    with pytest.raises(ValueError):
        save_checked([b"ab"], tmp_path / "x.bin", sha(b"abc"))
    assert (tmp_path / "x.bin").read_bytes() == b"old" and names(tmp_path) == ["x.bin"]
    save_checked([b"abc"], tmp_path / "x.bin", sha(b"abc"))
    assert (tmp_path / "x.bin").read_bytes() == b"abc"


def test_a_broken_connection_is_cleaned_up_and_reported(tmp_path):
    def broken():
        yield b"ab"
        raise ConnectionError("gone")

    with pytest.raises(ConnectionError, match="gone"):
        save_checked(broken(), tmp_path / "x.bin", sha(b"abc"))
    assert names(tmp_path) == []


def test_each_piece_is_written_before_the_next_is_asked_for(tmp_path):
    big = bytes(1 << 20)

    def pieces():
        for k in range(4):
            assert names(tmp_path) == ["x.bin.part"], "the pieces go to x.bin.part"
            assert (tmp_path / "x.bin.part").stat().st_size >= k * len(big) - (1 << 16)
            yield big

    save_checked(pieces(), tmp_path / "x.bin", sha(big * 4))
    assert (tmp_path / "x.bin").stat().st_size == 4 * len(big)


def test_the_final_name_never_shows_an_unfinished_file(tmp_path):
    def pieces():
        yield b"ab"
        assert not (tmp_path / "x.bin").exists()
        yield b"c"

    save_checked(pieces(), tmp_path / "x.bin", sha(b"abc"))


def test_the_hash_may_be_in_capital_letters(tmp_path):
    save_checked([b"abc"], tmp_path / "x.bin", sha(b"abc").upper())
    assert names(tmp_path) == ["x.bin"]


def test_an_empty_file_is_a_file(tmp_path):
    save_checked([], tmp_path / "x.bin", sha(b""))
    assert (tmp_path / "x.bin").read_bytes() == b""
