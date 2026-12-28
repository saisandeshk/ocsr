from solution import preference_pairs, revise

ASKED = []


def critique(text, rule):
    """A rule is a letter that must not be in the text."""
    ASKED.append((text, rule))
    return f"there is a {rule}" if rule in text else None


def rewrite(text, rule, problem):
    assert problem == f"there is a {rule}"
    # Without a "b" one writes a "c" instead, which another rule may not like.
    return text.replace(rule, "c" if rule == "b" else "")


def test_a_clean_answer_stays_as_it_is():
    assert revise("xyz", ["a", "b"], critique, rewrite, 3) == ("xyz", True)


def test_a_problem_is_corrected_and_checked_again():
    ASKED.clear()
    assert revise("xay", ["a"], critique, rewrite, 3) == ("xy", True)
    assert ASKED == [("xay", "a"), ("xy", "a")]


def test_the_next_rule_sees_the_new_version():
    ASKED.clear()
    revise("xab", ["a", "b"], critique, rewrite, 1)
    assert ASKED == [("xab", "a"), ("xb", "b")]


def test_a_correction_that_breaks_an_earlier_rule_is_found():
    # c is fine in the first round. Then b turns into c.
    assert revise("xb", ["c", "b"], critique, rewrite, 3) == ("x", True)


def test_after_the_last_round_it_is_not_clean():
    assert revise("xb", ["c", "b"], critique, rewrite, 1) == ("xc", False)
    # The version is fine now, but no round has shown it.
    assert revise("xa", ["a"], critique, rewrite, 1) == ("x", False)


def test_rules_that_contradict_each_other_come_to_an_end():
    flip = lambda text, rule, problem: {"a": "b", "b": "a"}[rule]
    answer, clean = revise("a", ["a", "b"], critique, flip, 5)
    assert not clean
    assert answer == "a"


def test_no_rules_leave_nothing_to_complain_about():
    assert revise("anything", [], critique, rewrite, 2) == ("anything", True)


def test_pairs_come_from_answers_that_got_better():
    drafts = {"one": "xa", "two": "xyz", "three": "ya"}
    pairs = preference_pairs(
        ["one", "two", "three"], drafts.get, ["a"], critique, rewrite, 3
    )
    assert pairs == [
        {"prompt": "one", "chosen": "x", "rejected": "xa"},
        {"prompt": "three", "chosen": "y", "rejected": "ya"},
    ]


def test_an_answer_that_never_gets_clean_gives_no_pair():
    drafts = {"p": "xb", "q": "xa"}
    pairs = preference_pairs(
        ["p", "q"], drafts.get, ["c", "b", "a"], critique, rewrite, 2
    )
    assert [p["prompt"] for p in pairs] == ["q"]
