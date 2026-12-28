import hashlib

import pytest

from _load import load_solution

Store = load_solution(__file__).Store


def files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def test_what_goes_in_comes_out(tmp_path):
    store = Store(tmp_path)
    for data in (b"", b"abc", bytes(range(256)) * 9):
        assert store.get(store.put(data)) == data


def test_the_name_is_the_hash(tmp_path):
    want = hashlib.sha256(b"abc").hexdigest()
    assert Store(tmp_path).put(b"abc") == want
    assert files(tmp_path) == [f"{want[:2]}/{want[2:]}"]


def test_the_same_content_is_stored_once(tmp_path):
    store = Store(tmp_path)
    digest = store.put(b"abc")
    path = tmp_path / digest[:2] / digest[2:]
    path.chmod(0o444)
    before = path.stat().st_mtime_ns
    assert (
        store.put(b"abc") == digest
        and path.stat().st_mtime_ns == before
        and len(files(tmp_path)) == 1
    )


def test_the_folder_may_be_missing_at_first(tmp_path):
    store = Store(tmp_path / "deep" / "store")
    assert "0" * 64 not in store
    assert (
        store.get(store.put(b"x")) == b"x" and store.root == tmp_path / "deep" / "store"
    )


def test_a_second_store_sees_the_same_contents(tmp_path):
    digest = Store(tmp_path).put(b"abc")
    assert digest in Store(tmp_path) and Store(tmp_path).get(digest) == b"abc"


def test_an_unknown_content_is_a_key_error(tmp_path):
    store = Store(tmp_path)
    store.put(b"abc")
    unknown = hashlib.sha256(b"other").hexdigest()
    assert unknown not in store
    with pytest.raises(KeyError):
        store.get(unknown)


def test_a_damaged_content_is_noticed(tmp_path):
    store = Store(tmp_path)
    digest = store.put(b"abc")
    path = tmp_path / digest[:2] / digest[2:]
    path.write_bytes(b"abd")
    with pytest.raises(ValueError):
        store.get(digest)


def test_nothing_outside_the_folder_is_read(tmp_path):
    (tmp_path / "secret").write_bytes(b"s")
    store = Store(tmp_path / "store")
    store.put(b"abc")
    for digest in ("../secret", "..", "", "zz" * 32):
        assert digest not in store
        with pytest.raises((KeyError, ValueError)):
            store.get(digest)
