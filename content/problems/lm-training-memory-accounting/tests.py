from solution import kept_bytes, most_tokens, training_memory

SHAPE = dict(layers=3, width=10, hidden=40)


def test_a_token_in_one_block_by_hand():
    # Five times 10, then 10 and two times 40: 140 numbers of 2 bytes
    assert kept_bytes(1, 1, 10, 40) == 280


def test_what_is_kept_grows_with_tokens_and_blocks():
    assert kept_bytes(7, 3, 10, 40) == 7 * 3 * 280


def test_the_four_parts_for_a_small_model():
    assert training_memory(1000, 2, **SHAPE) == {
        "weights": 4000,
        "gradients": 4000,
        "optimizer": 8000,
        "kept": 2 * 3 * 280,
    }


def test_as_many_tokens_as_fit_and_not_one_more():
    each = 3 * 280
    assert most_tokens(16_000 + 5 * each, 1000, **SHAPE) == 5
    assert most_tokens(16_000 + 5 * each - 1, 1000, **SHAPE) == 4


def test_a_model_that_does_not_fit_gets_no_tokens():
    assert most_tokens(15_000, 1000, **SHAPE) == 0
    assert most_tokens(16_000 + 100, 1000, **SHAPE) == 0
    assert most_tokens(1e9, 80e9, **SHAPE, recompute=True) == 0


def test_with_recomputing_only_one_block_is_kept_in_full():
    each = 3 * 10 * 2 + 280
    assert most_tokens(16_000 + 9 * each, 1000, **SHAPE, recompute=True) == 9
    assert most_tokens(16_000 + 9 * each - 1, 1000, **SHAPE, recompute=True) == 8


def test_recomputing_pays_off_more_for_deep_models():
    gain = lambda layers: (
        most_tokens(1e12, 0, layers, 100, 400, True)
        / most_tokens(1e12, 0, layers, 100, 400)
    )
    assert gain(2) < gain(8) < gain(64)
    assert gain(64) > 10


def test_the_number_of_tokens_is_whole():
    assert type(most_tokens(80e9, 3.1e9, 32, 2560, 10240)) is int
