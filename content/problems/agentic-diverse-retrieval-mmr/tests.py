import numpy as np

from _load import load_solution

mmr_select = load_solution(__file__).mmr_select

# Unit vectors: the angles to the query are 20, 10, -40 and 90 degrees.
QUERY = [1.0, 0.0]
DOCS = [[np.cos(a), np.sin(a)] for a in np.deg2rad([20, 10, -40, 90])]


def _by_definition(query, docs, k, lam):
    def cos(a, b):
        return float(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b))

    chosen = []
    while len(chosen) < min(k, len(docs)):
        scores = {}
        for i in range(len(docs)):
            if i not in chosen:
                worst = max((cos(docs[i], docs[j]) for j in chosen), default=0.0)
                scores[i] = lam * cos(query, docs[i]) - (1 - lam) * worst
        chosen.append(max(scores, key=lambda i: (scores[i], -i)))
    return chosen


def test_lambda_one_is_a_plain_search():
    assert mmr_select(QUERY, DOCS, 4, 1.0) == [1, 0, 2, 3]


def test_the_second_pick_is_something_new():
    # After document 1: 0.5 * cos 20 - 0.5 * cos 10 = -0.02 for document 0,
    # and 0.5 * cos 40 - 0.5 * cos 50 = 0.06 for document 2.
    assert mmr_select(QUERY, DOCS, 2, 0.5) == [1, 2]


def test_the_result_is_a_list_of_plain_integers():
    got = mmr_select(QUERY, DOCS, 2, 0.5)
    assert isinstance(got, list) and all(type(i) is int for i in got)


def test_the_length_of_a_vector_does_not_matter():
    docs = [[100 * x for x in DOCS[0]], DOCS[1], [0.01 * x for x in DOCS[2]], DOCS[3]]
    for lam in (0.2, 0.5, 1.0):
        assert mmr_select([7.0, 0.0], docs, 4, lam) == mmr_select(QUERY, DOCS, 4, lam)


def test_each_document_comes_once():
    assert sorted(mmr_select(QUERY, DOCS, 99, 0.1)) == [0, 1, 2, 3]
    assert sorted(mmr_select([1.0], [[1.0], [1.0], [1.0]], 3, 0.0)) == [0, 1, 2]


def test_equal_documents_are_picked_from_the_front():
    assert mmr_select([1.0, 0.0], [[0.0, 1.0], [1.0, 0.0], [1.0, 0.0]], 3, 1.0) == [
        1,
        2,
        0,
    ]


def test_a_document_that_points_away_gets_a_bonus():
    # After document 0 the closest similarities are 0 and -1:
    # scores 0.5 * 0 - 0.5 * 0 = 0 and 0.4 * -1 + 0.6 * 1 = 0.2.
    assert mmr_select([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]], 2, 0.4) == [
        0,
        2,
    ]


def test_all_picks_count_and_not_only_the_last():
    # After 0 and 1, document 2 is far from the last pick but a copy of the first:
    # 0.4 - 0.6 = -0.2.
    # Document 3 has 0.32 - 0.6 * 0.8 = -0.16.
    docs = [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0], [0.8, 0.6]]
    assert mmr_select([1.0, 0.0], docs, 3, 0.4) == [0, 1, 3]


def test_random_documents_against_the_definition():
    rng = np.random.default_rng(0)
    for lam in (0.1, 0.5, 0.8):
        query, docs = rng.normal(size=4), rng.normal(size=(15, 4))
        assert mmr_select(query.tolist(), docs.tolist(), 9, lam) == _by_definition(
            query, docs, 9, lam
        )


def test_vectors_of_zeros():
    with np.errstate(all="raise"):
        assert mmr_select([1.0, 0.0], [[0.0, 0.0], [1.0, 1.0]], 2, 0.5) == [1, 0]
        assert mmr_select([0.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], 1, 0.5) == [0]


def test_no_documents_and_nothing_wanted():
    assert (
        mmr_select([1.0, 2.0], [], 3, 0.5) == []
        and mmr_select(QUERY, DOCS, 0, 0.5) == []
    )


def test_a_search_among_many_documents():
    rng = np.random.default_rng(1)
    got = mmr_select(rng.normal(size=32), rng.normal(size=(1000, 32)), 40, 0.5)
    assert len(set(got)) == 40


def test_the_arguments_stay_as_they_were():
    query, docs = [3.0, 4.0], [[3.0, 4.0], [0.0, 2.0]]
    mmr_select(query, docs, 2, 0.5)
    assert query == [3, 4] and docs == [[3, 4], [0, 2]]
