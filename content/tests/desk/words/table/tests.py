import importlib.util
import itertools
import json
import os
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])
SOURCE = os.environ["SOURCE"]
MANY = [a + b + c for a, b, c in itertools.product("aeioubt", "lmnrstvw", "aeioudgkpsy")][:600]


@pytest.fixture(scope="module")
def Table():
    """The reader's class."""
    spec = importlib.util.spec_from_file_location("table", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Table


@pytest.fixture
def full(Table):
    t = Table()
    for i, w in enumerate(MANY):
        t.put(w, i + 1)
    return t


@pytest.fixture
def wide(Table):
    """A table with many slots, also as long as put and grow are not written."""
    t = Table()
    try:
        for i, w in enumerate(MANY):
            t.put(w, i + 1)
    except Exception:
        pass  # The tests of put say what is wrong with it.
    if len(t.slots) < 64:
        t = Table()
        t.slots = [[] for _ in range(1024)]
    return t


def test_every_slot_number_exists(Table, wide):
    for t in (Table(), wide):
        wrong = [w for w in MANY + ["a", "supercalifragilistic", "don't"] if not 0 <= t.slot(w) < len(t.slots)]
        assert wrong == [], "these words are sent to a slot that is not there"


def test_the_order_of_the_letters_counts(wide):
    same = {wide.slot("".join(p)) for p in itertools.permutations("stea")}
    assert len(same) >= 8, "words made of the same letters, such as seat and east, share too few slots"


def test_the_slot_is_worked_out_from_the_letters_alone(tmp_path):
    ask = f"import runpy; print([runpy.run_path({SOURCE!r})['Table']().slot(w) for w in {MANY[:40]!r}])"
    said = [
        subprocess.run(
            [PROGRAM[0], "-c", ask],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=20,
            env={**os.environ, "PYTHONHASHSEED": seed},
        ).stdout
        for seed in ("1", "2")
    ]
    assert said[0] and said[0] == said[1], "the slots differ from run to run, as Python's own hash() does"


def test_a_word_that_was_never_put_in_has_0(Table):
    assert Table().get("alice") == 0


def test_what_was_put_in_comes_out(Table):
    t = Table()
    t.put("alice", 7)
    t.put("hatter", 3)
    assert (t.get("alice"), t.get("hatter"), t.get("queen")) == (7, 3, 0)
    assert t.size == 2


def test_a_second_number_takes_the_place_of_the_first(Table):
    t = Table()
    t.put("alice", 7)
    t.put("alice", 8)
    assert t.get("alice") == 8
    assert t.size == 1, "alice was put in twice, and is still one word"


def test_six_hundred_words_and_each_keeps_its_own_number(full):
    lost = [w for i, w in enumerate(MANY) if full.get(w) != i + 1]
    assert lost == [], f"{len(lost)} of 600 words have another number than was put in"
    assert full.size == 600


def test_it_has_grown_with_the_words(full):
    assert len(full.slots) >= 300, "600 words are too many for so few slots"


def test_no_slot_holds_many_words(full):
    assert max(map(len, full.slots)) <= 12, "the words are not spread over the slots"


def test_no_dictionary_or_set_is_hidden_in_it(full):
    assert [k for k, v in vars(full).items() if isinstance(v, (dict, set, frozenset))] == []


def test_the_program_counts_a_text(tmp_path):
    (tmp_path / "small.txt").write_text("The Rabbit saw Alice, and Alice saw the rabbit. Alice ran.\n")
    r = subprocess.run([*PROGRAM, "small.txt"], cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert r.stderr == ""
    lines = r.stdout.splitlines()
    assert lines[0] == "11 words, 6 of them different"
    assert lines[-3:] == ["alice: 3", "rabbit: 2", "dragon: 0"]
