import numpy as np

from _load import load_solution

mod = load_solution(__file__)
cosine_search, center_by_kind = mod.cosine_search, mod.center_by_kind
retrieve_across_modalities = mod.retrieve_across_modalities


def two_kinds(seed, subjects=20, gap=2.0, d=32):
    rng = np.random.default_rng(seed)
    content, sides = rng.normal(size=(subjects, d)), gap * rng.normal(size=(2, d))
    near = lambda: content + 0.4 * rng.normal(size=content.shape)
    return near() + sides[0], np.vstack([near() + sides[0], near() + sides[1]])


def test_the_cosine_does_not_see_the_length():
    vectors = np.array([[10.0, 10], [0.1, 0], [-5, 0], [3, 1]])
    got = cosine_search(np.array([2.0, 0]), vectors, 3)
    assert got.shape == (3,) and np.array_equal(got, [1, 3, 0])


def test_equal_cosines_keep_their_order():
    vectors = np.array([[0.0, 1], [2, 0], [1, 0], [0, 3], [4, 0]])
    assert np.array_equal(
        cosine_search(np.array([1.0, 0]), vectors, 5), [1, 2, 4, 0, 3]
    )


def test_each_kind_loses_its_own_mean():
    vectors = np.array([[1.0, 5], [10, 0], [3, 7], [20, 2], [0, 9]])
    centered, means = center_by_kind(
        vectors, ["text", "picture", "text", "picture", "table"]
    )
    assert set(means) == {"text", "picture", "table"}
    assert np.allclose(means["text"], [2, 6]) and np.allclose(means["picture"], [15, 1])
    assert np.allclose(centered, [[-1, -1], [-5, -1], [1, 1], [5, 1], [0, 0]])


def test_without_centering_only_texts_are_found():
    questions, vectors = two_kinds(0)
    assert all(np.all(cosine_search(q, vectors, 10) < 20) for q in questions)


def test_the_text_and_the_picture_of_a_subject_come_first():
    questions, vectors = two_kinds(1)
    kinds = ["text"] * 20 + ["picture"] * 20
    for i, q in enumerate(questions):
        assert set(retrieve_across_modalities(q, vectors, kinds, 2).tolist()) == {
            i,
            i + 20,
        }


def test_the_kinds_can_be_mixed_and_the_question_a_picture():
    _, vectors = two_kinds(2)
    p = np.random.default_rng(3).permutation(40)
    kinds = [["text", "picture"][i // 20] for i in p]
    for i in range(20):
        got = retrieve_across_modalities(
            vectors[20 + i], vectors[p], kinds, 2, question_kind="picture"
        )
        assert p[got[0]] == 20 + i and p[got[1]] == i


def test_a_shift_of_one_kind_changes_nothing():
    questions, vectors = two_kinds(4)
    kinds, moved = ["text"] * 20 + ["picture"] * 20, vectors.copy()
    moved[20:] += 7
    a, b = (
        retrieve_across_modalities(questions[0], v, kinds, 40) for v in (vectors, moved)
    )
    assert np.array_equal(a, b)


def test_nothing_is_changed():
    questions, vectors = two_kinds(5)
    before, q = vectors.copy(), questions[0].copy()
    retrieve_across_modalities(
        questions[0], vectors, ["text"] * 20 + ["picture"] * 20, 3
    )
    assert np.array_equal(vectors, before) and np.array_equal(questions[0], q)
