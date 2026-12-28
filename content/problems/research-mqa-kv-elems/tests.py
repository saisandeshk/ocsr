import math

from solution import cache_bytes, longest_text

# With one number for each head and one byte: 2 bytes for each head and token
ONE = dict(head_dim=1, itemsize=1)


def test_a_layer_without_a_window_keeps_everything():
    assert (
        cache_bytes([{"kv_heads": 3}], 10, head_dim=4, itemsize=2) == 2 * 3 * 10 * 4 * 2
    )


def test_a_window_limits_what_is_kept():
    layers = [{"kv_heads": 2, "window": 5}]
    assert [cache_bytes(layers, n, **ONE) for n in (3, 5, 6, 1000)] == [12, 20, 20, 20]


def test_a_layer_that_shares_costs_nothing():
    layers = [{"kv_heads": 4}, {"same_as": 0}, {"kv_heads": 1}, {"same_as": 2}]
    assert cache_bytes(layers, 7, **ONE) == 2 * 5 * 7


def test_layers_can_have_different_numbers_of_heads():
    layers = [
        {"kv_heads": 1},
        {"kv_heads": 2, "window": 3},
        {"kv_heads": 5, "window": 8},
    ]
    assert cache_bytes(layers, 6, **ONE) == 2 * (6 + 2 * 3 + 5 * 6)


def test_the_longest_text_fits_and_the_next_one_does_not():
    layers = [{"kv_heads": 2}, {"kv_heads": 7, "window": 100}, {"same_as": 0}]
    for memory in (18, 1000, 1801, 5555, 10**9 + 1):
        n = longest_text(layers, memory, **ONE)
        assert (
            cache_bytes(layers, n, **ONE) <= memory < cache_bytes(layers, n + 1, **ONE)
        )
        assert type(n) is int


def test_only_windows_that_fit_allow_any_length():
    layers = [{"kv_heads": 1, "window": 4}, {"kv_heads": 1, "window": 9}]
    assert longest_text(layers, 26, **ONE) == math.inf
    assert longest_text(layers, 25, **ONE) == 8


def test_too_little_memory_for_a_single_token():
    assert longest_text([{"kv_heads": 8}], 15, **ONE) == 0
    assert longest_text([{"kv_heads": 8, "window": 3}], 15, **ONE) == 0


def test_a_huge_memory_does_not_take_forever():
    n = longest_text([{"kv_heads": 8}] * 32, 1e12, head_dim=128, itemsize=2)
    assert n == int(1e12) // (2 * 8 * 32 * 128 * 2)
