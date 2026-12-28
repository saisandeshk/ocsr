import pytest
from solution import affordable, cache_bytes, step_seconds

# One head costs 2 * 2 * 4 * 8 * 2 = 256 bytes for each conversation
SMALL = dict(layers=2, head_dim=4, tokens=8)


def test_keys_and_values_of_every_layer_count():
    assert cache_bytes(1, **SMALL) == 256
    assert cache_bytes(3, **SMALL, itemsize=1) == 384
    assert type(cache_bytes(8, 32, 128, 8192)) is int


def test_a_step_reads_the_weights_once_and_every_cache():
    assert step_seconds(
        cache=100, batch=5, weights=1500, bandwidth=1000
    ) == pytest.approx(2.0)


def test_with_enough_room_every_head_has_its_own():
    assert (
        affordable(6, **SMALL, batch=1, weights=0, memory=1e9, bandwidth=1e9, limit=1.0)
        == 6
    )


def test_the_memory_can_be_the_limit():
    # Four heads for each of two conversations: 2048 bytes and the weights
    card = dict(weights=100, bandwidth=1e9, limit=1.0)
    assert affordable(8, **SMALL, batch=2, memory=2148, **card) == 4
    assert affordable(8, **SMALL, batch=2, memory=2147, **card) == 2


def test_the_time_can_be_the_limit():
    card = dict(weights=100, memory=1e9, bandwidth=1000.0)
    assert affordable(8, **SMALL, batch=2, limit=2.148, **card) == 4
    assert affordable(8, **SMALL, batch=2, limit=2.1, **card) == 2


def test_only_numbers_that_divide_the_heads_are_possible():
    # There would be room for 5 of 6 heads
    assert (
        affordable(
            6, **SMALL, batch=1, weights=0, memory=5 * 256, bandwidth=1e9, limit=1.0
        )
        == 3
    )
    assert (
        affordable(
            7, **SMALL, batch=1, weights=0, memory=6 * 256, bandwidth=1e9, limit=1.0
        )
        == 1
    )


def test_if_not_even_one_head_fits_there_is_none():
    assert (
        affordable(4, **SMALL, batch=1, weights=0, memory=255, bandwidth=1e9, limit=1.0)
        is None
    )
    assert (
        affordable(
            4, **SMALL, batch=1, weights=2000, memory=1e9, bandwidth=1000, limit=1.0
        )
        is None
    )


def test_more_conversations_never_get_more_heads():
    card = dict(weights=16e9, memory=80e9, bandwidth=2e12, limit=0.05)
    got = [
        affordable(32, 32, 128, 8192, batch, **card) for batch in (1, 5, 20, 60, 200)
    ]
    assert got == sorted(got, reverse=True)
    assert got[0] == 32
