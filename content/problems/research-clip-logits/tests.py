import numpy as np
from solution import class_vectors, classify

rng = np.random.default_rng(0)


def test_a_single_sentence_only_gets_the_length_one():
    np.testing.assert_allclose(class_vectors([np.array([[3.0, 4.0]])]), [[0.6, 0.8]])


def test_every_sentence_counts_the_same_whatever_its_length():
    # The directions are (1, 0) and (0, 1), so the middle between them
    prompts = [np.array([[100.0, 0.0], [0.0, 0.5]])]
    np.testing.assert_allclose(class_vectors(prompts), [[0.5**0.5, 0.5**0.5]])


def test_classes_can_have_different_numbers_of_sentences():
    prompts = [rng.normal(size=(m, 6)) for m in (1, 5, 3)]
    classes = class_vectors(prompts)
    assert classes.shape == (3, 6)
    np.testing.assert_allclose(np.linalg.norm(classes, axis=1), 1)


def test_the_scores_are_scaled_cosines():
    images, classes = np.array([[2.0, 0.0]]), np.array([[5.0, 0.0], [0.0, 1.0]])
    np.testing.assert_allclose(
        classify(images, classes, scale=np.log(3)), [[0.75, 0.25]]
    )


def test_the_probabilities_of_a_picture_add_up_to_one():
    p = classify(rng.normal(size=(7, 4)), rng.normal(size=(3, 4)), scale=5.0)
    assert p.shape == (7, 3)
    np.testing.assert_allclose(p.sum(axis=1), 1)


def test_lengths_do_not_matter():
    images, classes = rng.normal(size=(4, 5)), rng.normal(size=(3, 5))
    want = classify(images, classes)
    np.testing.assert_allclose(
        classify(images * [[9], [0.1], [3], [1]], classes * [[2], [7], [0.01]]), want
    )


def test_a_large_scale_does_not_overflow():
    p = classify(
        np.array([[1.0, 0.0]]), np.array([[1.0, 0.0], [-1.0, 0.0]]), scale=1000.0
    )
    np.testing.assert_allclose(p, [[1, 0]])


def test_more_sentences_find_the_direction_better():
    truth = np.array([[1.0] + [0.0] * 49])
    near = [
        class_vectors([truth + rng.normal(0, 0.5, size=(m, 50))])[0, 0]
        for m in (1, 200)
    ]
    assert near[0] < 0.6 and near[1] > 0.95


def test_what_is_passed_in_stays_as_it_is():
    prompts, images = [rng.normal(size=(2, 3))], rng.normal(size=(2, 3))
    before = prompts[0].copy(), images.copy()
    classify(images, class_vectors(prompts))
    np.testing.assert_array_equal(prompts[0], before[0])
    np.testing.assert_array_equal(images, before[1])
