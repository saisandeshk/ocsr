from _load import load_solution

_module = load_solution(__file__)
kv_cache_bytes, max_batch, max_seq_len = (
    _module.kv_cache_bytes,
    _module.max_batch,
    _module.max_seq_len,
)

GIB = 1024**3


def test_a_small_cache_by_hand():
    # One layer, one head of 2 numbers, 3 words, 4 bytes: 12 numbers in the two arrays.
    assert kv_cache_bytes(1, 1, 2, 3, 1, 4) == 48


def test_one_word_of_a_large_model():
    # 32 layers of width 4096 in float16.
    assert kv_cache_bytes(32, 32, 128, 1, 1, 2) == 512 * 1024


def test_the_size_grows_with_every_factor():
    sizes = [5, 3, 7, 11, 2, 2]
    base = kv_cache_bytes(*sizes)
    for i in range(6):
        larger = sizes.copy()
        larger[i] *= 3
        assert kv_cache_bytes(*larger) == 3 * base


def test_a_request_that_fits_in_part_does_not_count():
    one = kv_cache_bytes(4, 2, 16, 100, 1, 2)
    assert [
        max_batch(free, 4, 2, 16, 100, 2) for free in (one - 1, one, 7 * one + one - 1)
    ] == [0, 1, 7]


def test_words_for_several_requests():
    word = kv_cache_bytes(4, 2, 16, 1, 3, 2)
    assert [
        max_seq_len(free, 4, 2, 16, 3, 2) for free in (word - 1, word, 50 * word + 1)
    ] == [0, 1, 50]


def test_one_more_would_be_too_much():
    free = 37 * GIB + 12_345
    batch = max_batch(free, 28, 6, 128, 3000, 2)
    assert (
        kv_cache_bytes(28, 6, 128, 3000, batch, 2)
        <= free
        < kv_cache_bytes(28, 6, 128, 3000, batch + 1, 2)
    )
    words = max_seq_len(free, 28, 6, 128, 5, 2)
    assert (
        kv_cache_bytes(28, 6, 128, words, 5, 2)
        <= free
        < kv_cache_bytes(28, 6, 128, words + 1, 5, 2)
    )


def test_huge_numbers_stay_exact():
    # Beyond 2^53 a float skips integers: rounded through one,
    # the result here is too large by one.
    n = 2**60 - 1
    assert kv_cache_bytes(1, 1, 1, n, 1, 1) == 2 * n
    got = max_batch(2 * n + 1, 1, 1, 1, 1, 1)
    assert got == n and isinstance(got, int)
    assert max_seq_len(2 * n + 1, 1, 1, 1, 1, 1) == n
