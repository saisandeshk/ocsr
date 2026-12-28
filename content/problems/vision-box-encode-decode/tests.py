import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
encode_boxes, decode_boxes = mod.encode_boxes, mod.decode_boxes


def random_boxes(rng, n):
    corner = rng.uniform(-50, 200, size=(n, 2))
    return np.concatenate([corner, corner + rng.uniform(2, 90, size=(n, 2))], axis=1)


def test_no_change_is_four_zeros():
    box = np.array([[3.0, 4.0, 13.0, 9.0]])
    assert np.allclose(encode_boxes(box, box), 0) and np.allclose(
        decode_boxes(np.zeros((1, 4)), box), box
    )


def test_the_four_numbers_of_one_pair():
    # Anchor: center (5, 10), size 10 x 20. Box: center (8, 25), size 6 x 40.
    got = encode_boxes(np.array([[5, 5, 11, 45]]), np.array([[0, 0, 10, 20]]))
    assert np.allclose(got, [[0.3, 0.75, math.log(0.6), math.log(2)]])


def test_the_box_of_four_numbers():
    # Center (5 + 0.5 * 10, 10 - 0.25 * 20) = (10, 5), size 20 x 10.
    got = decode_boxes(
        np.array([[0.5, -0.25, math.log(2), math.log(0.5)]]), np.array([[0, 0, 10, 20]])
    )
    assert np.allclose(got, [[0, 0, 20, 10]])


def test_there_and_back_again():
    rng = np.random.default_rng(0)
    gt, anchors = random_boxes(rng, 40), random_boxes(rng, 40)
    assert np.allclose(decode_boxes(encode_boxes(gt, anchors), anchors), gt)
    deltas = rng.normal(size=(40, 4))
    assert np.allclose(encode_boxes(decode_boxes(deltas, anchors), anchors), deltas)


def test_place_and_size_of_the_pair_do_not_matter():
    rng = np.random.default_rng(1)
    gt, anchors = random_boxes(rng, 10), random_boxes(rng, 10)
    move = np.array([30.0, -7.0, 30.0, -7.0])
    assert np.allclose(
        encode_boxes(gt, anchors), encode_boxes(gt * 6 + move, anchors * 6 + move)
    )


def test_twice_and_half_are_equally_far():
    anchor = np.array([[0.0, 0.0, 8.0, 8.0]])
    wide = encode_boxes(np.array([[-4.0, 0.0, 12.0, 8.0]]), anchor)
    narrow = encode_boxes(np.array([[2.0, 0.0, 6.0, 8.0]]), anchor)
    assert np.allclose(wide, -narrow) and wide[0, 2] > 0


def test_a_box_never_grows_beyond_the_limit():
    anchors = np.array([[0.0, 0.0, 2.0, 4.0]] * 3)
    got = decode_boxes(
        np.array([[0, 0, 900.0, 0], [0, 0, 0, 5.0], [0, 0, 4.0, 4.0]]), anchors
    )
    w, h = got[:, 2] - got[:, 0], got[:, 3] - got[:, 1]
    assert np.allclose(w, [125, 2, 2 * math.exp(4)]) and np.allclose(
        h, [4, 250, 4 * math.exp(4)]
    )


def test_far_smaller_is_allowed_and_encoding_has_no_limit():
    anchor = np.array([[0.0, 0.0, 1.0, 1.0]])
    got = decode_boxes(np.array([[0.0, 0.0, -9.0, 0.0]]), anchor)
    assert np.isclose(got[0, 2] - got[0, 0], math.exp(-9))
    assert np.allclose(
        encode_boxes(np.array([[0.0, 0.0, 1000.0, 1.0]]), anchor)[0, 2], math.log(1000)
    )


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(2)
    gt, anchors, deltas = (
        random_boxes(rng, 5),
        random_boxes(rng, 5),
        rng.normal(size=(5, 4)) * 9,
    )
    before = [x.copy() for x in (gt, anchors, deltas)]
    encode_boxes(gt, anchors)
    decode_boxes(deltas, anchors)
    assert all(np.array_equal(x, y) for x, y in zip((gt, anchors, deltas), before))
