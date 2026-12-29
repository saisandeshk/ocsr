import random
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
syndrome, encode, repair, read = mod.syndrome, mod.encode, mod.repair, mod.read


def distance(v, w):
    assert len(v) == len(w)
    return sum(a != b for a, b in zip(v, w))


def flip(word, *places):
    return [bit ^ (i in places) for i, bit in enumerate(word, start=1)]


def test_the_syndrome_of_a_few_words():
    assert syndrome([0] * 7) == 0
    assert syndrome([0, 0, 0, 0, 1, 0, 0]) == 5
    assert syndrome([1, 1, 1, 0, 0, 0, 0]) == 0 and syndrome([0, 0, 1, 0, 1, 0, 1]) == 1


def test_the_seven_bits_by_three_sums():
    # The usual form: each check bit is the sum of three data bits.
    for a, b, c, d in product([0, 1], repeat=4):
        want = [(a + b + d) % 2, (a + c + d) % 2, a, (b + c + d) % 2, b, c, d]
        assert list(encode([a, b, c, d])) == want


def test_words_of_the_code_differ_in_three_places():
    words = [encode(list(data)) for data in product([0, 1], repeat=4)]
    assert min(distance(v, w) for v in words for w in words if v != w) == 3


def test_every_word_is_repaired_to_the_nearest():
    for r, k in ((2, 1), (3, 4)):
        words = [list(encode(list(data))) for data in product([0, 1], repeat=k)]
        for word in product([0, 1], repeat=2**r - 1):
            near = [w for w in words if distance(w, word) <= 1]
            assert len(near) == 1 and list(repair(list(word))) == near[0]


def test_one_flip_does_no_harm():
    rng = random.Random(0)
    for r in range(2, 9):
        data = [rng.randint(0, 1) for _ in range(2**r - r - 1)]
        word = list(encode(data))
        assert len(word) == 2**r - 1 and list(read(word)) == data
        for i in rng.sample(range(1, 2**r), min(20, 2**r - 1)):
            assert syndrome(flip(word, i)) == i
            assert (
                list(repair(flip(word, i))) == word
                and list(read(flip(word, i))) == data
            )


def test_two_flips_lead_to_a_wrong_word():
    rng = random.Random(1)
    for _ in range(50):
        word = list(encode([rng.randint(0, 1) for _ in range(11)]))
        damaged = flip(word, *rng.sample(range(1, 16), 2))
        assert syndrome(damaged) != 0 and distance(repair(damaged), word) == 3


def test_the_arguments_stay_as_they_are():
    data, word = [1, 0, 0, 1], [1, 1, 1, 1, 1, 1, 0]
    encode(data), repair(word), read(word), syndrome(word)
    assert data == [1, 0, 0, 1] and word == [1, 1, 1, 1, 1, 1, 0]
