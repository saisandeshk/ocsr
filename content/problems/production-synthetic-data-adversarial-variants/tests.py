from _load import load_solution

robustness = load_solution(__file__).robustness


def loud(text):
    return "yes" if "YES" in text else "no"


def test_right_and_steady_are_counted():
    examples = [("YES a", "yes"), ("b", "no"), ("c", "yes"), ("YES", "yes")]
    assert robustness(loud, examples, {"small": str.lower}) == (
        0.75,
        0.25,
        {"small": 1.0},
    )


def test_without_changes_both_shares_are_the_same():
    assert robustness(loud, [("YES", "yes"), ("x", "yes")], {}) == (0.5, 0.5, {})


def test_unchanged_texts_do_not_count():
    examples = [("YES", "yes"), ("a", "no"), ("b", "no")]
    # Only the first text is changed at all, and it breaks. The others stay as they are.
    assert robustness(loud, examples, {"small": str.lower})[2] == {"small": 1.0}
    assert robustness(loud, examples, {"nothing": lambda t: t})[2] == {"nothing": None}


def test_wrong_examples_do_not_count_for_a_change():
    examples = [("YES", "no"), ("YES!", "yes"), ("YES, B", "yes")]
    plain, robust, broken = robustness(
        loud, examples, {"cut": lambda t: t[1:], "add": lambda t: t + "."}
    )
    assert plain == 2 / 3 and robust == 0 and broken == {"cut": 1.0, "add": 0.0}


def test_an_example_must_survive_every_change():
    examples = [("YES 1", "yes"), ("YES 2", "yes"), ("YES 3", "yes"), ("YES 4", "yes")]
    changes = {
        "one": lambda t: t.replace("YES 1", "yes 1"),
        "two": lambda t: t.lower() if "2" in t else t + " ",
        "both": lambda t: t.lower() if t[-1] in "12" else t,
    }
    assert robustness(loud, examples, changes) == (
        1.0,
        0.5,
        {"one": 1.0, "two": 0.25, "both": 1.0},
    )


def test_each_text_is_asked_only_once():
    asked = []

    def model(text):
        asked.append(text)
        return "no"

    changes = {
        "a": lambda t: t + "a",
        "again": lambda t: t + "a",
        "b": lambda t: t.upper(),
    }
    robustness(
        model,
        [("x", "no"), ("x", "no"), ("y", "no"), ("xa", "no"), ("w", "yes")],
        changes,
    )
    assert len(asked) == len(set(asked)), asked


def test_if_nothing_is_right_no_change_can_break_it():
    assert robustness(loud, [("a", "yes")], {"up": str.upper}) == (
        0.0,
        0.0,
        {"up": None},
    )
