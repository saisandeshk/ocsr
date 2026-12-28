import hashlib

from _load import load_solution

mod = load_solution(__file__)
manifest, fingerprint = mod.manifest, mod.fingerprint


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree(folder, files):
    for path, data in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)
    return folder


def test_every_file_in_every_folder_is_listed(tmp_path):
    tree(tmp_path, {"b.txt": b"1", "x/a.txt": b"2", "x/y/z/deep": b""})
    assert manifest(tmp_path) == {
        "b.txt": sha(b"1"),
        "x/a.txt": sha(b"2"),
        "x/y/z/deep": sha(b""),
    }


def test_folders_are_no_files(tmp_path):
    (tmp_path / "empty" / "inside").mkdir(parents=True)
    assert manifest(tmp_path) == {}


def test_hidden_files_count_as_well(tmp_path):
    tree(tmp_path, {".secret": b"s", ".git/head": b"h"})
    assert set(manifest(tmp_path)) == {".secret", ".git/head"}


def test_the_fingerprint_is_that_of_the_listed_lines():
    files = {"b": sha(b"2"), "a": sha(b"1")}
    text = f"{sha(b'1')}  a\n{sha(b'2')}  b\n"
    assert fingerprint(files) == sha(text.encode())


def test_the_order_of_the_entries_does_not_matter():
    a, b = (
        {"x": "1" * 64, "y": "2" * 64, "z": "3" * 64},
        {"z": "3" * 64, "x": "1" * 64, "y": "2" * 64},
    )
    assert fingerprint(a) == fingerprint(b)


def test_nothing_has_the_number_of_nothing():
    assert fingerprint({}) == sha(b"")


def test_two_copies_have_the_same_number_wherever_they_lie(tmp_path):
    files = {"a/1": b"x", "a/2": b"y", "b": b"z"}
    one = tree(tmp_path / "one", files)
    two = tree(tmp_path / "far" / "away", dict(reversed(files.items())))
    assert fingerprint(manifest(one)) == fingerprint(manifest(two))


def test_names_and_borders_are_part_of_it(tmp_path):
    kinds = [
        {"a": b"ab", "b": b"c"},
        {"a": b"a", "b": b"bc"},
        {"a": b"c", "b": b"ab"},
        {"cats/1": b"ab", "b": b"c"},
    ]
    numbers = {
        fingerprint(manifest(tree(tmp_path / str(k), files)))
        for k, files in enumerate(kinds)
    }
    assert len(numbers) == 4


def test_names_from_other_languages_work(tmp_path):
    tree(tmp_path, {"größe/日本.txt": b"1"})
    assert fingerprint(manifest(tmp_path)) == sha(
        f"{sha(b'1')}  größe/日本.txt\n".encode()
    )
