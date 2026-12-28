import random

from _load import load_solution

_module = load_solution(__file__)
shard_size = _module.shard_size
peak_gradient = _module.peak_gradient


def test_a_shard_is_rounded_up():
    assert [shard_size(n, 4) for n in (1, 4, 5, 8, 9)] == [1, 1, 2, 2, 3]
    assert shard_size(2**60 + 1, 2) == 2**59 + 1


def test_one_gpu_holds_the_whole_gradient_in_the_end():
    assert peak_gradient([5, 7, 9], 1) == 21


def test_a_single_layer_is_there_as_a_whole():
    assert peak_gradient([640], 64) == 640


def test_equal_layers_by_hand():
    # The last layer to come: 100 values of its own and three shards of 25.
    assert peak_gradient([100] * 4, 4) == 175


def test_a_large_layer_at_the_beginning_comes_last():
    assert peak_gradient([1000, 100, 100], 10) == 1020


def test_a_large_layer_at_the_end_comes_first():
    # First 1000, and later at most 100 + 10 + 100.
    assert peak_gradient([100, 100, 1000], 10) == 1000


def test_the_peak_can_lie_in_the_middle():
    # 40, then 10 + 200, then 10 + 50 + 30.
    assert peak_gradient([30, 200, 40], 4) == 210


def test_each_layer_is_cut_on_its_own():
    # Three layers with 5 values leave shards of 2 on 4 GPUs, not 15 / 4.
    assert peak_gradient([5, 5, 5, 5], 4) == 6 + 5


def test_random_models_against_a_list_of_what_is_there():
    rng = random.Random(0)
    for _ in range(200):
        layers, N = (
            [rng.randint(1, 60) for _ in range(rng.randint(1, 9))],
            rng.randint(1, 12),
        )
        moments = []
        for i, size in enumerate(layers):
            moments.append(size + sum(-(-later // N) for later in layers[i + 1 :]))
        assert peak_gradient(layers, N) == max(moments)


def test_the_list_of_layers_is_left_as_it_was():
    layers = [3, 1, 2]
    assert type(peak_gradient(layers, 2)) is int and layers == [3, 1, 2]
