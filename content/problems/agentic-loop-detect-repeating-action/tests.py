from _load import load_solution

_module = load_solution(__file__)
detect_repeating_action, repeated_block = (
    _module.detect_repeating_action,
    _module.repeated_block,
)


def _log(text):
    """One action per letter."""
    return [("tool", letter) for letter in text]


def test_three_times_in_a_row():
    assert detect_repeating_action(_log("aaaa"), 5, 3) == 3


def test_repeats_with_other_actions_between():
    assert detect_repeating_action(_log("abaca"), 5, 3) == 5
    assert detect_repeating_action(_log("abcbdb"), 5, 3) == 6


def test_the_window_forgets():
    assert detect_repeating_action(_log("abca"), 3, 2) is None
    assert detect_repeating_action(_log("abca"), 4, 2) == 4


def test_only_the_same_input_is_the_same_action():
    actions = [("read", "a"), ("read", "b"), ("write", "a"), ("read", "a")]
    assert detect_repeating_action(actions, 10, 2) == 4


def test_a_window_that_is_too_small_never_reports():
    assert detect_repeating_action(_log("aaaaaa"), 2, 3) is None


def test_a_threshold_of_one_reports_at_once():
    assert detect_repeating_action(_log("abc"), 5, 1) == 1


def test_a_circle_of_one():
    assert repeated_block(_log("xaaa"), 3) == 1
    assert repeated_block(_log("aa"), 3) is None


def test_a_circle_of_two_and_of_three():
    assert repeated_block(_log("xyababab"), 3) == 2
    assert repeated_block(_log("abcabc"), 2) == 3


def test_the_smallest_circle_counts():
    assert repeated_block(_log("aaaaaa"), 2) == 1
    assert repeated_block(_log("abababab"), 2) == 2


def test_a_block_may_hold_the_same_action_twice():
    assert repeated_block(_log("etutetut"), 2) == 4


def test_a_circle_may_start_anywhere():
    # The end is cba cba, whatever the agent did first.
    assert repeated_block(_log("acbacba"), 2) == 3


def test_all_blocks_have_to_be_equal():
    assert repeated_block(_log("abacab"), 3) is None
    assert repeated_block(_log("ababxab"), 2) is None
    assert repeated_block(_log("abxbabab"), 3) is None


def test_a_circle_that_was_left_does_not_count():
    assert repeated_block(_log("abababx"), 3) is None


def test_an_empty_log():
    assert detect_repeating_action([], 5, 2) is None and repeated_block([], 2) is None


def test_the_log_stays_as_it_was():
    log = _log("ababab")
    detect_repeating_action(log, 3, 2)
    repeated_block(log, 3)
    assert log == _log("ababab")
