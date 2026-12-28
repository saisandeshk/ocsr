import numpy as np
import pytest
from solution import bits_per_byte, perplexity


def test_one_chance_in_ten_each_time_is_a_perplexity_of_ten():
    assert perplexity(np.log([0.1, 0.1, 0.1])) == pytest.approx(10.0)


def test_the_perplexity_is_a_geometric_mean():
    # Chances of 1/2 and 1/8: as unsure as 1/4 twice
    assert perplexity(np.log([1 / 2, 1 / 8])) == pytest.approx(4.0)


def test_a_model_that_knows_everything_needs_no_bits():
    assert perplexity(np.zeros(4)) == pytest.approx(1.0)
    assert bits_per_byte(np.zeros(4), "abcd") == pytest.approx(0.0)


def test_one_bit_for_each_letter_with_even_chances():
    assert bits_per_byte(np.log([0.5] * 6), "abcdef") == pytest.approx(1.0)


def test_the_loss_of_all_tokens_is_shared_by_all_bytes():
    # Two tokens with 4 and 8 bits for a text of six bytes
    assert bits_per_byte(np.log([1 / 16, 1 / 256]), "banana") == pytest.approx(2.0)


def test_letters_with_several_bytes_count_with_all_of_them():
    # 2 + 3 + 4 bytes
    assert bits_per_byte(np.log([1 / 2**9] * 2), "é漢😀") == pytest.approx(2.0)


def test_other_tokens_for_the_same_chances_change_only_the_perplexity():
    text = "ten bytes!"
    small, large = np.log([0.5] * 10), np.log([0.25] * 5)
    assert bits_per_byte(small, text) == pytest.approx(bits_per_byte(large, text))
    assert perplexity(large) == pytest.approx(2 * perplexity(small))


def test_both_results_are_plain_floats():
    assert type(perplexity(np.array([-1.0]))) is float
    assert type(bits_per_byte(np.array([-1.0]), "a")) is float
