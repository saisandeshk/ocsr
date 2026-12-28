import random

from _load import load_solution

_module = load_solution(__file__)
digest = _module.digest
block_keys = _module.block_keys
tokens_to_compute = _module.tokens_to_compute


def test_the_keys_form_a_chain():
    first = digest("", [1, 2])
    assert block_keys([1, 2, 3, 4], 2) == [first, digest(first, [3, 4])]


def test_only_full_blocks_have_a_key():
    assert len(block_keys(list(range(11)), 4)) == 2
    assert block_keys([1, 2, 3], 4) == [] and block_keys([], 4) == []


def test_the_same_block_after_another_beginning_has_another_key():
    a, b = block_keys([1, 1, 7, 7], 2), block_keys([2, 2, 7, 7], 2)
    assert a[0] != b[0] and a[1] != b[1]
    c = block_keys([7, 7, 7, 7], 2)
    assert c[0] != c[1]


def test_the_first_request_finds_nothing():
    assert tokens_to_compute([[1, 2, 3, 4, 5]], 2) == [5]


def test_a_common_beginning_is_reused():
    assert tokens_to_compute([[1, 2, 3, 4, 5, 6, 7], [1, 2, 3, 4, 9, 9, 9]], 2) == [
        7,
        3,
    ]


def test_the_last_token_is_always_computed():
    same = [1, 2, 3, 4]
    assert tokens_to_compute([same, same, [*same, 5]], 2) == [4, 2, 1]
    assert tokens_to_compute([[1], [1], [1]], 1) == [1, 1, 1]


def test_nothing_is_reused_after_the_first_difference():
    # The third block is known under its own key, but not after this second block.
    assert tokens_to_compute([[1, 1, 2, 2, 3, 3, 4], [1, 1, 9, 9, 3, 3, 4]], 2) == [
        7,
        5,
    ]


def test_a_block_that_is_only_partly_the_same_does_not_count():
    assert tokens_to_compute([[1, 2, 3, 4, 5, 6], [1, 2, 3, 9, 5, 6]], 4) == [6, 6]


def test_a_chat_that_grows_turn_by_turn():
    chat = list(range(100))
    assert tokens_to_compute([chat[:20], chat[:45], chat[:81], chat[:100]], 10) == [
        20,
        25,
        41,
        20,
    ]


def test_random_requests_against_a_search_for_the_longest_beginning():
    rng = random.Random(0)
    for _ in range(100):
        b = rng.randint(1, 4)
        requests = [
            [rng.randint(0, 1) for _ in range(rng.randint(1, 14))] for _ in range(8)
        ]
        want = []
        for i, r in enumerate(requests):
            starts = {
                tuple(old[:k])
                for old in requests[:i]
                for k in range(b, len(old) + 1, b)
            }
            found = max(
                (k for k in range(0, len(r), b) if k == 0 or tuple(r[:k]) in starts),
                default=0,
            )
            want.append(len(r) - found)
        assert tokens_to_compute(requests, b) == want
