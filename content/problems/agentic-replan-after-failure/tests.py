from _load import load_solution

mod = load_solution(__file__)
plan, reach = mod.plan, mod.reach


def road(a, b, cost):
    return f"{a}{b}", {a}, {b}, {a}, cost


ROADS = [
    road("a", "b", 1),
    road("b", "c", 1),
    road("a", "c", 5),
    road("b", "d", 9),
    road("c", "d", 2),
    road("d", "a", 1),
]


def test_a_goal_that_is_true_already_needs_nothing():
    assert plan({"a", "x"}, {"x"}, ROADS) == [] and reach(
        {"a"}, {"a"}, ROADS, None
    ) == (True, [])


def test_the_cheapest_way_and_not_the_shortest():
    assert plan({"a"}, {"c"}, ROADS) == ["ab", "bc"] and plan({"a"}, {"d"}, ROADS) == [
        "ab",
        "bc",
        "cd",
    ]


def test_no_way_is_none():
    assert plan({"a"}, {"z"}, ROADS) is None and plan({"z"}, {"a"}, ROADS) is None


def test_several_needs_and_several_goals():
    actions = [
        ("buy flour", {"money"}, {"flour"}, set(), 1),
        ("buy eggs", {"money"}, {"eggs"}, {"money"}, 1),
        ("bake", {"flour", "eggs"}, {"cake"}, {"flour", "eggs"}, 1),
    ]
    # The eggs take the last of the money, so the flour has to come first.
    assert plan({"money"}, {"cake"}, actions) == ["buy flour", "buy eggs", "bake"]
    assert plan({"money"}, {"cake", "flour"}, actions) is None


def test_what_an_action_removes_and_adds_is_true_afterwards():
    assert plan({"x"}, {"x", "y"}, [("swap", {"x"}, {"x", "y"}, {"x"}, 1)]) == ["swap"]


def test_a_failure_leads_to_another_way_from_there():
    closed = lambda name: name != "bc"
    assert reach({"a"}, {"c"}, ROADS, closed) == (True, ["ab", "bc", "bd", "da", "ac"])


def test_what_an_action_does_not_touch_stays_true():
    window = ("window", {"b", "ladder"}, {"c"}, {"b"}, 5)
    actions = [road("a", "b", 1), road("b", "c", 1), window]
    got = reach({"a", "ladder"}, {"c"}, actions, lambda name: name != "bc")
    assert got == (True, ["ab", "bc", "window"])


def test_a_failed_action_is_not_attempted_again():
    assert reach({"a"}, {"c"}, ROADS, lambda name: False) == (False, ["ab", "ac"])


def test_everything_works_without_a_new_plan():
    assert reach({"a"}, {"d"}, ROADS, lambda name: True) == (True, ["ab", "bc", "cd"])


def test_nothing_that_is_passed_in_changes():
    facts, actions = {"a"}, list(ROADS)
    reach(facts, {"c"}, actions, lambda name: name != "bc")
    assert facts == {"a"} and actions == ROADS


def test_a_world_with_many_facts_is_searched_quickly():
    n = 12
    actions = [
        (f"flip {i}", {f"{i} off"}, {f"{i} on"}, {f"{i} off"}, 1 + i / 100)
        for i in range(n)
    ]
    facts = {f"{i} off" for i in range(n)}
    assert plan(facts, {"3 on", "7 on"}, actions) in (
        ["flip 3", "flip 7"],
        ["flip 7", "flip 3"],
    )
