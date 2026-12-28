import random

import pytest
from _load import load_solution

_module = load_solution(__file__)
percentile = _module.percentile
report = _module.report


def test_percentiles_of_four_values():
    values = [40.0, 10.0, 30.0, 20.0]
    assert [percentile(values, q) for q in (1, 25, 26, 50, 51, 75, 76, 100)] == [
        10,
        10,
        20,
        20,
        30,
        30,
        40,
        40,
    ]


def test_the_99th_of_a_hundred_and_of_a_few():
    assert percentile(list(range(1, 101)), 99) == 99
    assert percentile(list(range(1, 151)), 99) == 149
    assert percentile([3, 1, 2], 99) == 3 and percentile([7], 50) == 7


def test_a_percentile_is_the_first_value_that_covers_enough():
    rng = random.Random(0)
    for _ in range(200):
        values, q = (
            [rng.randint(0, 20) for _ in range(rng.randint(1, 40))],
            rng.randint(1, 100),
        )
        enough = [
            v for v in values if 100 * sum(w <= v for w in values) >= q * len(values)
        ]
        assert percentile(values, q) == min(enough)


def test_one_request_by_hand():
    got = report([(2.0, [3.0, 3.5, 4.5, 6.0])])
    assert got == pytest.approx(
        {
            "ttft_p50": 1.0,
            "ttft_p99": 1.0,
            "gap_p50": 1.0,
            "gap_p99": 1.5,
            "throughput": 1.0,
        }
    )


def test_there_is_no_gap_between_two_requests():
    got = report([(0.0, [1.0, 1.25]), (5.0, [9.0, 9.25])])
    assert got["gap_p99"] == pytest.approx(0.25)
    assert got["ttft_p50"] == pytest.approx(1.0) and got["ttft_p99"] == pytest.approx(
        4.0
    )


def test_the_throughput_counts_from_the_first_arrival_to_the_last_token():
    # The request that came first stands last, and is over before the other.
    got = report([(4.0, [5.0, 12.0]), (2.0, [3.0, 4.0, 5.0])])
    assert got["throughput"] == pytest.approx(5 / 10)


def test_requests_with_a_single_token_have_no_gaps():
    got = report([(0.0, [0.5]), (0.0, [2.0])])
    assert got["gap_p50"] is None and got["gap_p99"] is None
    assert got["ttft_p99"] == pytest.approx(2.0) and got["throughput"] == pytest.approx(
        1.0
    )


def test_rare_pauses_show_only_in_the_tail():
    stamps, now = [], 0.0
    for i in range(1001):
        now += 2.0 if i % 50 == 49 else 0.02
        stamps.append(now)
    got = report([(0.0, stamps)])
    assert got["gap_p50"] == pytest.approx(0.02) and got["gap_p99"] == pytest.approx(
        2.0
    )


def test_nothing_that_was_passed_in_is_changed():
    values, requests = [3.0, 1.0, 2.0], [(1.0, [2.0, 3.0])]
    percentile(values, 50)
    report(requests)
    assert values == [3.0, 1.0, 2.0] and requests == [(1.0, [2.0, 3.0])]
