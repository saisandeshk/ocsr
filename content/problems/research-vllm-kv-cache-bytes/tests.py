import numpy as np
from _load import load_solution

_module = load_solution(__file__)
kv_cache_bytes = _module.kv_cache_bytes
longest_context = _module.longest_context


def test_it_agrees_with_real_arrays():
    layers, heads, d, seq = 3, 4, 5, 7
    cache = [
        (np.zeros((heads, seq, d), np.float16), np.zeros((heads, seq, d), np.float16))
        for _ in range(layers)
    ]
    assert kv_cache_bytes(layers, heads, d, seq, 2) == sum(
        k.nbytes + v.nbytes for k, v in cache
    )


def test_the_example_of_the_paper():
    # Kwon and others, "Efficient Memory Management for LLM Serving
    # with PagedAttention": OPT-13B with 40 layers and 5120 numbers takes 800 KB
    # for a token and 1.6 GB for 2048 tokens.
    assert kv_cache_bytes(40, 40, 128, 1, 2) == 800 * 1024
    assert round(kv_cache_bytes(40, 40, 128, 2048, 2) / 2**30, 1) == 1.6


def test_an_empty_conversation_takes_nothing():
    assert kv_cache_bytes(32, 32, 128, 0, 2) == 0


def test_the_memory_is_shared_by_all_conversations():
    # 2 * 1 * 1 * 5 * 1 = 10 bytes for a token.
    assert longest_context(1000, 1, 1, 1, 5, 1) == 100
    assert longest_context(1000, 4, 1, 1, 5, 1) == 25


def test_the_length_is_rounded_down():
    assert longest_context(1079, 4, 1, 1, 5, 1) == 26
    assert longest_context(39, 4, 1, 1, 5, 1) == 0


def test_shared_keys_and_values_make_room():
    memory = 24 * 2**30
    full, shared = (longest_context(memory, 16, 80, heads, 128, 2) for heads in (64, 8))
    assert 0 <= shared - 8 * full < 8  # both are rounded down


def test_one_token_more_does_not_fit():
    for batch, heads, nbytes in ((3, 7, 2), (5, 2, 1), (1, 9, 4)):
        n = longest_context(10**7 + 3, batch, 6, heads, 11, nbytes)
        assert batch * kv_cache_bytes(6, heads, 11, n, nbytes) <= 10**7 + 3
        assert batch * kv_cache_bytes(6, heads, 11, n + 1, nbytes) > 10**7 + 3


def test_the_results_are_whole_numbers():
    assert (
        type(kv_cache_bytes(2, 2, 2, 2, 2)) is int
        and type(longest_context(100, 1, 1, 1, 1, 1)) is int
    )
