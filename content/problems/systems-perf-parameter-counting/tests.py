import pytest
from solution import count_weights

SMALL = dict(
    vocab=10,
    width=4,
    layers=1,
    heads=2,
    kv_heads=2,
    hidden=8,
    places=0,
    gated=False,
    bias=False,
    tied=True,
)
GPT2 = dict(vocab=50257, width=768, layers=12, heads=12, kv_heads=12, hidden=3072)
GPT2 |= dict(places=1024, gated=False, bias=True, tied=True)
LLAMA2 = dict(vocab=32000, width=4096, layers=32, heads=32, kv_heads=32, hidden=11008)
LLAMA2 |= dict(places=0, gated=True, bias=False, tied=False)
LLAMA3 = LLAMA2 | dict(vocab=128256, kv_heads=8, hidden=14336)


def test_a_tiny_model_part_by_part():
    parts = {
        "embeddings": 40,
        "attention": 4 * 16,
        "feed_forward": 2 * 32,
        "norms": 3 * 4,
        "output": 0,
    }
    assert count_weights(SMALL) == parts


@pytest.mark.parametrize(
    "config, total",
    [(GPT2, 124_439_808), (LLAMA2, 6_738_415_616), (LLAMA3, 8_030_261_248)],
    ids=["gpt2", "llama2", "llama3"],
)
def test_the_count_is_that_of_the_real_model(config, total):
    assert sum(count_weights(config).values()) == total


def test_a_bias_is_one_number_for_each_output():
    without, with_bias = count_weights(SMALL), count_weights(SMALL | {"bias": True})
    assert with_bias["attention"] - without["attention"] == 4 * 4
    assert with_bias["feed_forward"] - without["feed_forward"] == 8 + 4
    assert with_bias["norms"] == 2 * without["norms"]
    assert with_bias["embeddings"] == without["embeddings"]


def test_fewer_heads_for_keys_make_two_matrices_smaller():
    assert count_weights(SMALL | {"kv_heads": 1})["attention"] == 16 + 2 * 8 + 16


def test_smaller_matrices_have_smaller_biases():
    parts = count_weights(SMALL | {"kv_heads": 1, "bias": True})
    assert parts["attention"] == (16 + 4) + 2 * (8 + 2) + (16 + 4)


def test_the_number_of_heads_alone_changes_nothing():
    assert count_weights(SMALL | {"heads": 4, "kv_heads": 4}) == count_weights(SMALL)


def test_an_output_of_its_own_costs_another_table():
    assert count_weights(SMALL | {"tied": False})["output"] == 40


def test_places_and_a_gate_are_counted():
    parts = count_weights(SMALL | {"places": 6, "gated": True})
    assert parts["embeddings"] == 40 + 24
    assert parts["feed_forward"] == 3 * 32


def test_all_counts_are_whole_numbers_and_the_config_stays():
    config = dict(LLAMA3)
    assert all(type(n) is int for n in count_weights(config).values())
    assert config == LLAMA3
