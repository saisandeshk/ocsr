import numpy as np
import pytest

from _load import load_solution

make_pairs = load_solution(__file__).make_pairs

DOCS = [["a1", "a2", "a3"], ["b1", "b2"], ["c1", "c2", "c3", "c4"]]


def test_each_sentence_with_a_next_one_starts_a_pair():
    got = make_pairs(DOCS, np.random.default_rng(0))
    assert [pair[0] for pair in got] == ["a1", "a2", "b1", "c1", "c2", "c3"]


def test_a_real_pair_is_what_the_text_says():
    follows = {"a1": "a2", "a2": "a3", "b1": "b2", "c1": "c2", "c2": "c3", "c3": "c4"}
    pairs = [
        p for seed in range(30) for p in make_pairs(DOCS, np.random.default_rng(seed))
    ]
    real = [(a, b) for a, b, label in pairs if label == 1]
    assert real
    assert all(follows[a] == b for a, b in real)


def test_a_made_up_pair_crosses_documents():
    pairs = [
        p for seed in range(100) for p in make_pairs(DOCS, np.random.default_rng(seed))
    ]
    made_up = [(a, b) for a, b, label in pairs if label == 0]
    assert made_up
    assert all(a[0] != b[0] for a, b in made_up)
    # Every sentence of the others comes up, the first and the last of a document too.
    assert {b for a, b in made_up if a[0] == "a"} == {
        "b1",
        "b2",
        "c1",
        "c2",
        "c3",
        "c4",
    }


def test_half_of_the_pairs_are_real():
    # 4000 throws have a standard deviation of 0.008.
    docs = [[f"d{i}s{k}" for k in range(1001)] for i in range(4)]
    labels = [label for _, _, label in make_pairs(docs, np.random.default_rng(1))]
    assert len(labels) == 4000
    assert set(labels) == {0, 1}
    assert abs(np.mean(labels) - 0.5) < 0.035


def test_every_sentence_of_the_others_is_equally_likely():
    # Document b has 1 of the 10 other sentences, so about a tenth of the draws,
    # not half of them.
    docs = [[f"a{k}" for k in range(4001)], ["b0"], [f"c{k}" for k in range(9)]]
    drawn = [
        b
        for a, b, label in make_pairs(docs, np.random.default_rng(2))
        if label == 0 and a[0] == "a"
    ]
    assert abs(np.mean([b == "b0" for b in drawn]) - 0.1) < 0.035


def test_a_document_of_one_sentence_starts_no_pair():
    got = make_pairs([["alone"], ["x1", "x2"]], np.random.default_rng(0))
    assert len(got) == 1
    assert got[0] in [("x1", "x2", 1), ("x1", "alone", 0)]


def test_two_documents_with_the_same_text_are_two_documents():
    # The first can draw from the second, and its label is 0 because
    # it is another document.
    twice = [["same", "text"], ["same", "text"]]
    labels = {
        p[2]
        for seed in range(20)
        for p in make_pairs(twice, np.random.default_rng(seed))
    }
    assert labels == {0, 1}


def test_a_single_document_is_refused():
    # Whatever the coin says, so several seeds.
    for seed in range(8):
        with pytest.raises(ValueError):
            make_pairs([["a", "b"]], np.random.default_rng(seed))


def test_the_same_seed_gives_the_same_pairs():
    docs = [[f"{d}{k}" for k in range(200)] for d in "ab"]
    assert make_pairs(docs, np.random.default_rng(3)) == make_pairs(
        docs, np.random.default_rng(3)
    )


def test_the_documents_stay_as_they_were():
    docs = [["a1", "a2"], ["b1", "b2"]]
    make_pairs(docs, np.random.default_rng(0))
    assert docs == [["a1", "a2"], ["b1", "b2"]]
