import pytest

from _load import load_solution

S = load_solution(__file__)


def ones(filled):
    return sum(byte.bit_count() for byte in filled.bits)


def test_a_new_filter_denies_everything():
    new = S.BloomFilter(100, 3)
    assert new.may_contain("a") is False and ones(new) == 0


def test_an_added_item_is_never_denied():
    small = S.BloomFilter(3000, 4)
    words = [f"word {n}" for n in range(1000)]
    for n, word in enumerate(words):
        small.add(word)
        assert small.may_contain(word) is True
        assert small.may_contain(words[n // 2]), (
            "an item was forgotten when others came"
        )


@pytest.mark.parametrize(
    "size, wanted", [(1, 1), (8, 1), (9, 2), (1000, 125), (1001, 126)]
)
def test_a_byte_holds_eight_bits(size, wanted):
    bits = S.BloomFilter(size, 2).bits
    assert isinstance(bits, bytearray) and len(bits) == wanted


def test_the_bits_at_the_places_of_the_items_are_set():
    some = S.BloomFilter(997, 5)
    wanted = set()
    for n in range(60):
        some.add(f"item {n}")
        wanted.update(S.places(f"item {n}", 5, 997))
        assert ones(some) == len(wanted)


def test_asking_and_adding_again_change_nothing():
    some = S.BloomFilter(200, 3)
    some.add("a")
    before = bytes(some.bits)
    some.may_contain("b"), some.add("a")
    assert bytes(some.bits) == before


def test_a_filter_that_is_full_says_perhaps_to_everything():
    full = S.BloomFilter(16, 2)
    for n in range(200):
        full.add(str(n))
    assert ones(full) == 16 and full.may_contain("never added")


@pytest.mark.parametrize(
    "items, error, wanted",
    [
        (1000, 0.01, (9586, 7)),
        (1000, 0.001, (14378, 10)),
        (50, 0.5, (73, 1)),
        (1000, 0.9, (220, 1)),
        (1, 0.01, (10, 7)),
    ],
)
def test_the_size_follows_from_the_error(items, error, wanted):
    size, hashes = S.size_for(items, error)
    assert (
        (size, hashes) == wanted and isinstance(size, int) and isinstance(hashes, int)
    )


def test_the_error_is_as_large_as_planned():
    planned = S.BloomFilter(*S.size_for(5000, 0.02))
    for n in range(5000):
        planned.add(f"in {n}")
    wrong = sum(planned.may_contain(f"out {n}") for n in range(20_000)) / 20_000
    assert 0.015 < wrong < 0.025, (
        f"{wrong:.1%} of the foreign items were taken for known ones"
    )
