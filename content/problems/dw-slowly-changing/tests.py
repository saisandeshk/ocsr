import random

from _load import load_solution

mod = load_solution(__file__)
Row, load, key_at, sales_by_city = mod.Row, mod.load, mod.key_at, mod.sales_by_city


def test_a_change_closes_one_row_and_opens_another():
    rows = load([], {"a": "X", "b": "Y"}, 5)
    assert rows == [Row(1, "a", "X", 5), Row(2, "b", "Y", 5)]
    later = load(rows, {"b": "Z", "a": "X"}, 9)
    assert later == [Row(1, "a", "X", 5), Row(2, "b", "Y", 5, 9), Row(3, "b", "Z", 9)]
    assert rows == [Row(1, "a", "X", 5), Row(2, "b", "Y", 5)]


def test_the_same_source_again_changes_nothing():
    rows = load(load([], {"a": "X"}, 1), {"a": "Y", "b": "X"}, 2)
    assert load(rows, {"a": "Y", "b": "X"}, 2) == rows
    assert load(rows, {"b": "X", "a": "Y"}, 7) == rows


def test_who_leaves_and_comes_back_gets_a_new_row():
    rows = load([], {"a": "X", "b": "Y"}, 1)
    rows = load(rows, {"b": "Y"}, 4)
    assert rows[0] == Row(1, "a", "X", 1, 4)
    rows = load(rows, {"b": "Y"}, 5)
    assert rows[0] == Row(1, "a", "X", 1, 4)
    rows = load(rows, {"a": "X", "b": "Y"}, 6)
    assert rows[2:] == [Row(3, "a", "X", 6)]


def test_a_city_that_comes_back_is_a_new_period():
    rows = []
    for day, city in enumerate("XYX"):
        rows = load(rows, {"a": city}, day)
    assert [r.city for r in rows] == ["X", "Y", "X"] and [r.key for r in rows] == [
        1,
        2,
        3,
    ]


def test_the_row_of_a_day_long_ago():
    rows = [
        Row(4, "a", "X", 3, 6),
        Row(7, "b", "X", 1),
        Row(9, "a", "Y", 6, 8),
        Row(12, "a", "X", 10),
    ]
    found = [key_at(rows, "a", day) for day in (2, 3, 5, 6, 7, 8, 9, 10, 99)]
    assert found == [None, 4, 4, 9, 9, None, None, 12, 12]
    assert key_at(rows, "nobody", 5) is None


def test_day_zero_is_a_day_like_any_other():
    rows = load(load([], {"a": "X"}, -1), {"a": "Y"}, 0)
    assert rows == [Row(1, "a", "X", -1, 0), Row(2, "a", "Y", 0)]
    assert load(rows, {"a": "Y"}, 3) == rows
    assert key_at(rows, "a", -1) == 1 and key_at(rows, "a", 0) == 2


def test_two_reports_of_the_same_orders():
    rows = [
        Row(1, "a", "X", 0, 5),
        Row(2, "b", "Y", 0),
        Row(3, "a", "Y", 5, 8),
        Row(4, "a", "Z", 8),
    ]
    orders = [("a", 7, 1), ("a", 4, 10), ("b", 6, 100), ("a", 8, 1000)]
    assert sales_by_city(rows, orders, True) == {"X": 10, "Y": 101, "Z": 1000}
    assert sales_by_city(rows, orders, False) == {"Y": 100, "Z": 1011}


def test_somebody_who_has_left_keeps_the_last_city():
    rows = [Row(1, "a", "X", 0, 5), Row(2, "a", "Y", 5, 8)]
    assert sales_by_city(rows, [("a", 1, 3)], False) == {"Y": 3}


def test_random_years_against_a_diary():
    rng = random.Random(8)
    for _ in range(40):
        rows, diary, shop = [], [], {}
        for day in range(40):
            for who in "abcdef":
                if rng.random() < 0.1:
                    shop[who] = rng.choice("XYZ")
                elif rng.random() < 0.05:
                    shop.pop(who, None)
            rows = load(rows, dict(shop), day)
            diary.append(dict(shop))
        assert [r.key for r in rows] == list(range(1, len(rows) + 1))
        city = {r.key: r.city for r in rows}
        for day, page in enumerate(diary):
            for who in "abcdef":
                key = key_at(rows, who, day)
                assert (city[key] if key else None) == page.get(who)
        for a, b in zip(rows, rows[1:]):
            assert a.since <= b.since
