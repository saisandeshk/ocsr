import numpy as np

from _load import load_solution

solve_analogy = load_solution(__file__).solve_analogy

VOCAB = ["man", "woman", "king", "queen", "apple"]
# The columns: royal, male or female, fruit.
E = np.array(
    [
        [0.0, 1.0, 0.0],
        [0.0, -1.0, 0.0],
        [1.0, 1.0, 0.0],
        [1.0, -1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]
)


def test_man_is_to_woman_as_king_is_to_queen():
    assert solve_analogy(E, VOCAB, "man", "woman", "king") == "queen"


def test_the_step_goes_the_other_way_too():
    assert solve_analogy(E, VOCAB, "woman", "man", "queen") == "king"
    assert solve_analogy(E, VOCAB, "king", "man", "queen") == "woman"


def test_the_nearest_word_is_one_of_the_question():
    # The target is [1, 0.2]. "c" at [1, 0] has the cosine 0.98, "d" at [1, 1] has 0.83,
    # "e" at [-1, 0] is far.
    small = np.array([[0.0, 1.0], [0.0, 1.2], [1.0, 0.0], [1.0, 1.0], [-1.0, 0.0]])
    assert solve_analogy(small, ["a", "b", "c", "d", "e"], "a", "b", "c") == "d"


def test_all_three_words_are_excluded():
    for words in (
        ("man", "woman", "queen"),
        ("queen", "king", "man"),
        ("apple", "queen", "king"),
    ):
        assert solve_analogy(E, VOCAB, *words) not in words


def test_a_long_vector_has_no_advantage():
    # The target is [1, -1, 0].
    # The dot product of the last word is 100, that of "queen" 2.
    longer = E.copy()
    longer[4] = [100.0, 0.0, 300.0]
    assert solve_analogy(longer, VOCAB, "man", "woman", "king") == "queen"


def test_a_short_vector_has_no_disadvantage():
    shorter = E.copy()
    shorter[3] *= 0.001
    shorter[4] = [1.0, -0.5, 1.0]
    assert solve_analogy(shorter, VOCAB, "man", "woman", "king") == "queen"


def test_the_nearest_by_angle_not_by_distance():
    # The target is [1, -1, 0].
    # "queen" points there from far away, "apple" is close and points elsewhere.
    far = E.copy()
    far[3] *= 50
    far[4] = [1.0, 0.0, 0.0]
    assert solve_analogy(far, VOCAB, "man", "woman", "king") == "queen"


def test_a_vector_of_zeros_scores_zero():
    with_pad = np.vstack([np.zeros(3), E])
    with np.errstate(divide="raise", invalid="raise"):
        assert (
            solve_analogy(with_pad, ["pad", *VOCAB], "man", "woman", "king") == "queen"
        )


def test_zero_is_better_than_a_negative_cosine():
    # The target is [1, 0]. The word "back" points away from it,
    # and "pad" points nowhere.
    small = np.array([[0.0, 1.0], [0.0, 1.0], [1.0, 0.0], [-1.0, 0.0], [0.0, 0.0]])
    assert solve_analogy(small, ["a", "b", "c", "back", "pad"], "a", "b", "c") == "pad"


def test_the_first_of_two_equal_words_wins():
    small = np.array([[1.0, 1.0], [1.0, 0.0], [0.0, 1.0], [0.0, 0.0], [1.0, 1.0]])
    # The target is b - a + c with a = [0, 0], so [1, 1].
    assert solve_analogy(small, ["d1", "b", "c", "a", "d2"], "a", "b", "c") == "d1"


def test_the_table_stays_as_it_was():
    table, words = E.copy(), list(VOCAB)
    solve_analogy(table, words, "man", "woman", "king")
    assert np.array_equal(table, E)
    assert words == VOCAB
