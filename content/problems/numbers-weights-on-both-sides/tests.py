from itertools import product

from _load import load_solution

mod = load_solution(__file__)
digits, value, weigh = mod.digits, mod.value, mod.weigh


def test_the_first_numbers_by_hand():
    want = {1: [1], 2: [-1, 1], 3: [0, 1], 4: [1, 1], 5: [-1, -1, 1], 6: [0, -1, 1]}
    for n, d in want.items():
        assert digits(n) == d, n


def test_zero_has_no_digits():
    assert digits(0) == [] and value([]) == 0 and value([0, 0]) == 0


def test_a_negative_number_has_all_digits_flipped():
    for n in range(1, 200):
        assert digits(-n) == [-d for d in digits(n)]


def test_the_value_of_every_short_list():
    for d in product((-1, 0, 1), repeat=4):
        assert value(list(d)) == d[0] + 3 * d[1] + 9 * d[2] + 27 * d[3]


def test_four_places_reach_from_minus_40_to_40():
    got = {tuple(digits(n)) for n in range(-40, 41)}
    assert len(got) == 81 and max(map(len, got)) == 4
    assert len(digits(41)) == 5 == len(digits(-41))


def test_digits_and_value_undo_each_other():
    for n in [*range(-2000, 2000), 10**200 + 7, -(3**150), (3**99 - 1) // 2]:
        d = digits(n)
        assert set(d) <= {-1, 0, 1} and (not d or d[-1] != 0)
        assert value(d) == n


def test_the_scale_is_balanced():
    for n in range(1, 1000):
        beside, other = weigh(n)
        assert n + sum(beside) == sum(other)
        assert beside == sorted(beside) and other == sorted(other)
        used = beside + other
        assert len(set(used)) == len(used)
        assert all(w in {3**k for k in range(8)} for w in used)


def test_a_thing_of_25_grams():
    assert tuple(map(list, weigh(25))) == ([3], [1, 27])
    assert tuple(map(list, weigh(13))) == ([], [1, 3, 9])
