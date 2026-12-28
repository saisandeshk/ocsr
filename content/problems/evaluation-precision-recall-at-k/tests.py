import math

from _load import load_solution

_module = load_solution(__file__)
precision_at_k = _module.precision_at_k
recall_at_k = _module.recall_at_k

RANKED, RELEVANT = ["a", "b", "c", "d", "e"], {"a", "c", "z"}


def test_precision_looks_at_the_places():
    assert precision_at_k(RANKED, RELEVANT, 1) == 1.0
    assert math.isclose(precision_at_k(RANKED, RELEVANT, 3), 2 / 3)
    assert math.isclose(precision_at_k(RANKED, RELEVANT, 5), 2 / 5)


def test_recall_looks_at_what_was_wanted():
    assert math.isclose(recall_at_k(RANKED, RELEVANT, 1), 1 / 3)
    assert math.isclose(recall_at_k(RANKED, RELEVANT, 3), 2 / 3)
    assert math.isclose(recall_at_k(RANKED, RELEVANT, 5), 2 / 3)


def test_a_short_list_wastes_its_places():
    assert precision_at_k(["a"], {"a"}, 4) == 0.25
    assert recall_at_k(["a"], {"a"}, 4) == 1.0


def test_nothing_is_relevant():
    assert (
        precision_at_k(RANKED, set(), 3) == 0.0 and recall_at_k(RANKED, set(), 3) == 0.0
    )


def test_no_results_at_all():
    assert (
        precision_at_k([], RELEVANT, 3) == 0.0 and recall_at_k([], RELEVANT, 3) == 0.0
    )


def test_no_places_or_fewer():
    for k in (0, -1, -3):
        assert (
            precision_at_k(RANKED, RELEVANT, k) == 0.0
            and recall_at_k(RANKED, RELEVANT, k) == 0.0
        )


def test_a_list_with_doubles_counts_each_thing_once():
    assert recall_at_k(RANKED, ["a", "a", "q"], 2) == 0.5
    assert precision_at_k(RANKED, ["a", "a", "c"], 4) == 0.5


def test_results_can_be_numbers():
    assert precision_at_k([7, 3, 9], [9, 7], 2) == 0.5


def test_recall_never_falls_with_more_places():
    values = [recall_at_k(RANKED, RELEVANT, k) for k in range(8)]
    assert values == sorted(values)


def test_the_results_are_floats():
    assert (
        type(precision_at_k(RANKED, RELEVANT, 2)) is float
        and type(recall_at_k(RANKED, set(), 2)) is float
    )
