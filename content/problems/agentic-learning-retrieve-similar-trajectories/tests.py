from _load import load_solution

Experience = load_solution(__file__).Experience


def filled(*runs):
    e = Experience()
    for task, steps, success in runs:
        e.add(task, steps.split(), success)
    return e


def test_nothing_similar_means_no_plan():
    assert Experience().best_plan("anything") is None
    assert filled(("bake bread", "mix bake", True)).best_plan("fix the car") is None


def test_the_plan_of_a_similar_task_that_went_well():
    e = filled(("bake bread", "mix bake", True), ("fix the car", "lift screw", True))
    assert e.best_plan("bake a cake") == ["mix", "bake"]


def test_a_failure_makes_way_for_an_unlucky_plan():
    # The same task: 0.5 / 2 for the one that failed, 1.5 / 2 for the other.
    e = filled(("open jar", "hit", False), ("open jar", "twist", True))
    assert e.best_plan("open jar") == ["twist"]


def test_one_success_does_not_beat_many():
    many = [("open jar", "warm twist", i != 3) for i in range(10)]
    # 1.5 / 2 = 0.75 against 9.5 / 11 = 0.86.
    assert filled(("open jar", "hit", True), *many).best_plan("open jar") == [
        "warm",
        "twist",
    ]


def test_a_similar_run_counts_for_more_than_a_distant_one():
    # For "a b c": three far successes with 1/5 each are 1.1 / 1.6,
    # a near failure and success are 1.5 / 3 with 1 each.
    far = [("c d e", "far", True)] * 3
    e = filled(*far, ("a b c", "near", True), ("a b c", "near", False))
    assert e.best_plan("a b c") == ["far"]
    e.add("a b c", ["near"], True)
    e.add("a b c", ["near"], True)
    assert e.best_plan("a b c") == ["near"]


def test_the_two_halves_of_the_score_belong_to_one_fraction():
    # 1 / 1.5 for the first plan, and 1.5 / 2.5 for the second one.
    e = filled(("a", "one", True), ("a b", "two", True), ("b", "two", False))
    assert e.best_plan("a b") == ["one"]


def test_words_are_compared_without_their_capitals():
    assert filled(("Open Jar", "twist", True)).best_plan("open lid") == ["twist"]
    assert filled(("open jar", "twist", True)).best_plan("OPEN lid") == ["twist"]


def test_of_equal_plans_the_first_one_stored_wins():
    e = filled(("a b", "one", True), ("a b", "two", True), ("a b", "three", True))
    assert e.best_plan("a b") == ["one"]


def test_the_steps_belong_to_the_caller():
    e, steps = Experience(), ["twist"]
    e.add("open jar", steps, True)
    steps.append("drop")
    e.best_plan("open jar").append("cry")
    assert e.best_plan("open jar") == ["twist"]
