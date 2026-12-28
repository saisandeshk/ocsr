import math

from _load import load_solution

mod = load_solution(__file__)
normalize, exact, f1 = mod.normalize_answer, mod.exact_match, mod.token_f1


def test_the_steps_of_normalizing():
    assert normalize("The Cat, sat!") == "cat sat"
    assert normalize("  a\t b\n c ") == "b c"
    assert normalize("U.S.A.") == "usa" and normalize("Notre-Dame") == "notredame"


def test_articles_are_whole_words():
    assert normalize("another theme an-d Athens") == "another theme and athens"
    assert normalize("(The) end") == "end" and normalize("the a an") == ""


def test_an_exact_match_ignores_the_style():
    assert exact("The Eiffel Tower.", ["eiffel tower"]) == 1.0
    assert exact("Eiffel", ["eiffel tower"]) == 0.0


def test_one_of_several_references_is_enough():
    assert (
        exact("1889", ["in 1889", "1889!", "the year 1889"]) == 1.0
        and exact("1889", []) == 0.0
    )


def test_words_in_common_are_counted():
    # 2 of 4 words are right, and 2 of 3 are found: 2 * 1/2 * 2/3 / (7/6)
    assert math.isclose(f1("red car and bike", "red bike today"), 4 / 7)


def test_a_repeated_word_counts_as_often_as_in_both():
    assert math.isclose(f1("no no no", "no no"), 2 * (2 / 3) / (2 / 3 + 1))
    assert math.isclose(f1("no", "no no"), 2 * 0.5 / 1.5)


def test_the_order_of_the_words_is_not_seen():
    assert f1("the dog bit a man", "man bit dog") == 1.0


def test_answers_without_any_words():
    assert (
        f1("", "the") == 1.0
        and f1("the!", "yes") == 0.0
        and f1("yes", "") == 0.0
        and f1("yes", "no") == 0.0
    )


def test_the_scores_are_floats():
    assert [
        type(x) for x in (exact("a", ["b"]), f1("x", "x"), f1("x", "y"), f1("", ""))
    ] == [float] * 4
