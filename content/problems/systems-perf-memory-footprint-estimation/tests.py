import pytest

from _load import load_solution

mod = load_solution(__file__)
fixed_bytes, largest_batch = mod.fixed_bytes, mod.largest_batch


def test_each_optimizer_has_its_copies():
    assert [fixed_bytes(10, o) for o in ("sgd", "momentum", "adam")] == [80, 120, 160]


def test_seven_billion_weights_do_not_fit_on_one_card():
    assert round(fixed_bytes(7_000_000_000, "adam") / 2**30) == 104


def test_the_rest_is_shared_by_the_examples():
    # 1000 - 160 = 840 bytes, and 40 for each example.
    assert largest_batch(1000, 10, "adam", 10) == 21


def test_an_example_that_fits_exactly_counts():
    assert (
        largest_batch(160 + 80, 10, "adam", 10) == 2
        and largest_batch(160 + 79, 10, "adam", 10) == 1
    )


def test_smaller_numbers_allow_more_examples():
    assert (
        largest_batch(1000, 10, "sgd", 10, bytes_each=2) == 46
        and largest_batch(1000, 10, "sgd", 10) == 23
    )


def test_a_model_that_does_not_fit_leaves_no_room():
    assert (
        largest_batch(100, 10, "adam", 10) == 0
        and largest_batch(160, 10, "adam", 10) == 0
    )


def test_the_results_are_whole_numbers():
    big = largest_batch(24 * 2**30, 123_456_789, "momentum", 987_654)
    assert type(big) is int and type(fixed_bytes(3, "sgd")) is int
    used = fixed_bytes(123_456_789, "momentum") + 4 * 987_654 * big
    assert used <= 24 * 2**30 < used + 4 * 987_654


def test_an_unknown_optimizer_is_refused():
    with pytest.raises(ValueError):
        fixed_bytes(10, "adamm")
