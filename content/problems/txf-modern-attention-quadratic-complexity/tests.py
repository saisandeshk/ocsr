from _load import load_solution

_module = load_solution(__file__)
attention_compute_cost, ffn_compute_cost = (
    _module.attention_compute_cost,
    _module.ffn_compute_cost,
)
attention_memory_elements, longest_context = (
    _module.attention_memory_elements,
    _module.longest_context,
)


def test_the_scores_of_a_tiny_text():
    # 3 * 3 scores, and each takes 5 multiplications and 5 additions.
    assert attention_compute_cost(3, 5) == 90


def test_the_feed_forward_layer_of_a_tiny_text():
    # 3 words, 7 numbers for each, and each number takes 5 multiplications
    # and 5 additions.
    assert ffn_compute_cost(3, 5, 7) == 210


def test_the_weights_of_all_heads():
    assert attention_memory_elements(3, 4) == 36


def test_twice_the_length():
    assert attention_compute_cost(200, 64) == 4 * attention_compute_cost(100, 64)
    assert attention_memory_elements(200, 8) == 4 * attention_memory_elements(100, 8)
    assert ffn_compute_cost(200, 64, 256) == 2 * ffn_compute_cost(100, 64, 256)


def test_attention_takes_over_at_the_width_of_the_hidden_layer():
    for d_model, d_ff in ((768, 3072), (512, 2048), (4096, 11008)):
        assert attention_compute_cost(d_ff, d_model) == ffn_compute_cost(
            d_ff, d_model, d_ff
        )
        assert attention_compute_cost(d_ff - 1, d_model) < ffn_compute_cost(
            d_ff - 1, d_model, d_ff
        )
        assert attention_compute_cost(d_ff + 1, d_model) > ffn_compute_cost(
            d_ff + 1, d_model, d_ff
        )


def test_the_longest_text_by_hand():
    # Ten words with 2 heads in float32 take 2 * 100 * 4 = 800 bytes.
    assert longest_context(800, num_heads=2, bytes_per_number=4) == 10
    assert longest_context(799, num_heads=2, bytes_per_number=4) == 9
    assert longest_context(967, num_heads=2, bytes_per_number=4) == 10
    assert longest_context(968, num_heads=2, bytes_per_number=4) == 11


def test_nothing_fits_into_too_little_memory():
    assert longest_context(7, num_heads=2, bytes_per_number=4) == 0


def test_the_longest_text_fits_and_one_word_more_does_not():
    for memory in (10**9, 24 * 2**30, 80 * 10**9, 10**12 + 7):
        for num_heads, num_bytes in ((1, 1), (12, 2), (32, 4)):
            T = longest_context(memory, num_heads, num_bytes)
            assert attention_memory_elements(T, num_heads) * num_bytes <= memory
            assert attention_memory_elements(T + 1, num_heads) * num_bytes > memory


def test_a_root_that_a_float_gets_wrong():
    # A float has 53 bits. The root of (10 ** 9) ** 2 - 1 comes out as 10 ** 9 with it.
    assert longest_context(10**18 - 1, num_heads=1, bytes_per_number=1) == 10**9 - 1


def test_the_results_are_whole_numbers():
    got = (
        attention_compute_cost(3, 5),
        ffn_compute_cost(3, 5, 7),
        attention_memory_elements(3, 4),
        longest_context(9, 1, 1),
    )
    assert all(type(n) is int for n in got)
