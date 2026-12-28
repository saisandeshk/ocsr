from _load import load_solution

mod = load_solution(__file__)
count, VGG16 = mod.count, mod.VGG16


def pairs(layers, shape):
    return [tuple(p) for p in count(layers, shape)]


def test_one_convolution_by_hand():
    # 5 filters of 2 * 3 * 3 weights and a bias, at 4 * 6 places.
    assert pairs([("conv", 5, 3)], (2, 4, 6)) == [(5 * 19, 5 * 18 * 24)]


def test_pooling_costs_nothing_and_halves_the_map():
    got = pairs([("pool",), ("conv", 1, 1)], (3, 7, 10))
    assert got == [(0, 0), (4, 3 * 3 * 5)]


def test_a_linear_layer_takes_all_numbers():
    assert pairs([("linear", 10), ("linear", 3)], (2, 5, 4)) == [
        (41 * 10, 400),
        (33, 30),
    ]


def test_the_layers_hand_on_their_maps():
    got = pairs([("conv", 8, 3), ("conv", 4, 1), ("pool",), ("linear", 2)], (3, 6, 6))
    assert got == [(8 * 28, 8 * 27 * 36), (4 * 9, 32 * 36), (0, 0), (2 * 37, 72)]


def test_the_known_number_of_weights_of_vgg():
    counts = pairs(VGG16, (3, 224, 224))
    assert sum(w for w, _ in counts) == 138_357_544
    assert max(w for w, _ in counts) == 102_764_544 and len(counts) == 21


def test_the_work_grows_with_the_picture_and_the_weights_do_not():
    convolutions = VGG16[:18]
    small, large = (
        pairs(convolutions, (3, 224, 224)),
        pairs(convolutions, (3, 448, 448)),
    )
    assert [w for w, _ in small] == [w for w, _ in large]
    assert [4 * m for _, m in small] == [m for _, m in large]


def test_without_layers_there_is_nothing_to_count():
    assert count([], (3, 224, 224)) == []
