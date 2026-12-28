from math import isclose, sqrt

from _load import load_solution

_module = load_solution(__file__)
warmup, cosine, both = (
    _module.linear_warmup_lr,
    _module.cosine_decay_lr,
    _module.warmup_cosine_lr,
)


def test_the_way_up_is_a_straight_line():
    assert [warmup(s, 4, 2.0) for s in range(5)] == [0.0, 0.5, 1.0, 1.5, 2.0]


def test_the_warmup_stays_at_the_top():
    assert warmup(5, 4, 2.0) == warmup(1000, 4, 2.0) == 2.0


def test_the_wave_has_its_ends_and_its_middle_in_the_right_places():
    assert isclose(cosine(0, 10, 3.0, 1.0), 3.0)
    assert isclose(cosine(5, 10, 3.0, 1.0), 2.0)
    assert isclose(cosine(10, 10, 3.0, 1.0), 1.0)
    assert isclose(cosine(10, 10, 3.0), 0.0, abs_tol=1e-12)


def test_a_quarter_of_the_way_down():
    # cos(45 degrees) is half the root of 2: slower at first than a straight line,
    # which would be at 0.75.
    assert isclose(cosine(1, 4, 1.0), 0.5 + sqrt(2) / 4)


def test_the_decay_stays_at_the_bottom():
    assert isclose(cosine(11, 10, 3.0, 1.0), 1.0)
    assert isclose(cosine(99, 10, 3.0, 1.0), 1.0)


def test_both_parts_meet_without_a_jump():
    rates = [both(s, 100, 1000, 1.0, 0.1) for s in range(1101)]
    assert max(abs(a - b) for a, b in zip(rates, rates[1:])) <= 0.0100001
    assert rates[0] == 0.0
    assert isclose(rates[100], 1.0)
    assert isclose(rates[550], 0.55)
    assert isclose(rates[1000], 0.1)
    assert isclose(rates[1100], 0.1)


def test_it_only_rises_before_the_top_and_only_falls_after_it():
    rates = [both(s, 10, 50, 1.0) for s in range(51)]
    assert all(a < b for a, b in zip(rates[:11], rates[1:11]))
    assert all(a > b for a, b in zip(rates[10:], rates[11:]))


def test_without_a_warmup_the_decay_begins_at_once():
    assert [both(s, 0, 8, 2.0, 0.5) for s in range(9)] == [
        cosine(s, 8, 2.0, 0.5) for s in range(9)
    ]
