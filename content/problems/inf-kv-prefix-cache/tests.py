import hashlib

from _load import load_solution

_module = load_solution(__file__)
block_hashes, prefix_cache_lookup = _module.block_hashes, _module.prefix_cache_lookup


def _look(tokens, block_size, store):
    got = prefix_cache_lookup(tokens, block_size, store)
    assert got["reused_tokens"] == got["blocks_reused"] * block_size
    return got["blocks_reused"], got["tokens_to_prefill"]


def test_a_hash_by_its_definition():
    first = hashlib.sha256(b"SEED|1,2").hexdigest()
    second = hashlib.sha256(f"{first}|3,4".encode()).hexdigest()
    assert block_hashes([1, 2, 3, 4], 2) == [first, second]
    assert first.startswith("31c353c25f87a878")


def test_only_full_blocks_have_a_hash():
    assert len(block_hashes(list(range(7)), 3)) == 2 and len(block_hashes(list(range(6)), 3)) == 2
    assert block_hashes([1, 2], 3) == [] and block_hashes([], 3) == []


def test_large_ids_are_not_mixed_up():
    # Without a separator, 1 and 23 would look like 12 and 3.
    assert block_hashes([1, 23], 2) != block_hashes([12, 3], 2)


def test_the_hash_of_a_block_depends_on_its_beginning():
    one, two = block_hashes([1, 2, 5, 6, 7, 8], 2), block_hashes([3, 4, 5, 6, 7, 8], 2)
    assert not set(one) & set(two)


def test_an_empty_store_knows_nothing():
    got = prefix_cache_lookup([9, 9, 9, 9, 9], 2, [])
    assert got["blocks_reused"] == 0 and got["tokens_to_prefill"] == [9, 9, 9, 9, 9]
    assert got["updated_cache_store"] == sorted(block_hashes([9, 9, 9, 9], 2))


def test_the_same_beginning_is_found():
    store = block_hashes([1, 2, 3, 4, 5, 6], 2)
    assert _look([1, 2, 3, 4, 7, 8, 9], 2, store) == (2, [7, 8, 9])
    assert _look([1, 2, 3, 4, 5, 6], 2, store) == (3, [])


def test_a_difference_within_a_block_loses_that_block():
    store = block_hashes([1, 2, 3, 4], 2)
    assert _look([1, 2, 3, 9], 2, store) == (1, [3, 9])
    assert _look([9, 2, 3, 4], 2, store) == (0, [9, 2, 3, 4])


def test_a_rest_is_never_known():
    store = prefix_cache_lookup([1, 2, 3], 2, [])["updated_cache_store"]
    assert _look([1, 2, 3], 2, store) == (1, [3])


def test_a_gap_ends_the_search():
    # The first block was thrown away, and the later two are still there.
    store = block_hashes([1, 2, 3, 4, 5, 6], 2)
    assert _look([1, 2, 3, 4, 5, 6], 2, store[1:]) == (0, [1, 2, 3, 4, 5, 6])
    assert _look([1, 2, 3, 4, 5, 6], 2, [store[0], store[2]]) == (1, [3, 4, 5, 6])


def test_the_store_grows_and_stays_sorted():
    first = prefix_cache_lookup([1, 2, 3, 4], 2, [])["updated_cache_store"]
    second = prefix_cache_lookup([1, 2, 5, 6], 2, first)["updated_cache_store"]
    assert len(first) == 2 and len(second) == 3
    assert second == sorted(set(first) | set(block_hashes([1, 2, 5, 6], 2)))


def test_the_arguments_stay_as_they_were():
    tokens, store = [1, 2, 3], ["z", "a"]
    got = prefix_cache_lookup(tokens, 2, store)
    got["tokens_to_prefill"].append(0)
    assert tokens == [1, 2, 3] and store == ["z", "a"]
