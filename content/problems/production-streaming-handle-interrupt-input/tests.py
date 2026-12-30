from _load import load_solution

play = load_solution(__file__).play

STEPS = [("a", 2, True), ("b", 3, False), ("c", 4, True)]


def test_without_messages_all_steps_are_done():
    assert play(STEPS, []) == (
        [(2, "done", "a"), (5, "done", "b"), (9, "done", "c")],
        [],
    )


def test_a_note_is_read_between_two_steps():
    log, left = play(STEPS, [(1, "note", "x"), (3, "note", "y"), (4, "note", "z")])
    assert log == [
        (2, "done", "a"),
        (2, "read", "x"),
        (5, "done", "b"),
        (5, "read", "y"),
        (5, "read", "z"),
        (9, "done", "c"),
    ]
    assert left == []


def test_a_stop_breaks_off_what_can_be_broken_off():
    assert play(STEPS, [(1.5, "stop", "")]) == (
        [(1.5, "cut", "a"), (1.5, "stopped", "")],
        [],
    )


def test_what_was_done_before_the_cut_stays_in_the_log():
    assert play(STEPS, [(1, "note", "x"), (6, "stop", "")])[0] == [
        (2, "done", "a"),
        (2, "read", "x"),
        (5, "done", "b"),
        (6, "cut", "c"),
        (6, "stopped", ""),
    ]


def test_other_steps_are_finished_first():
    assert play(STEPS, [(3, "stop", "")])[0] == [
        (2, "done", "a"),
        (5, "done", "b"),
        (5, "stopped", ""),
    ]


def test_a_stop_at_the_end_of_a_step_cuts_nothing():
    assert play(STEPS, [(2, "stop", "")])[0] == [(2, "done", "a"), (2, "stopped", "")]
    assert play(STEPS, [(9, "stop", "")])[0][-2:] == [
        (9, "done", "c"),
        (9, "stopped", ""),
    ]


def test_a_stop_that_comes_too_late_does_nothing():
    assert play(STEPS, [(9.5, "stop", "")]) == play(STEPS, []) and play(
        [], [(0, "stop", "")]
    ) == ([], [])


def test_only_the_first_stop_counts():
    assert play(STEPS, [(3, "stop", "p"), (4, "stop", "q")]) == play(
        STEPS, [(3, "stop", "")]
    )


def test_unread_notes_are_left():
    # The last step has no other after it, so nobody reads what comes during it.
    assert play(STEPS, [(6, "note", "x"), (20, "note", "y")]) == (
        play(STEPS, [])[0],
        ["x", "y"],
    )
    log, left = play(STEPS, [(1, "note", "x"), (3, "note", "y"), (4, "stop", "")])
    assert left == ["y"] and (5, "read", "y") not in log


def test_what_is_left_keeps_its_order():
    messages = [
        (0, "later", "1"),
        (1, "note", "2"),
        (3, "note", "3"),
        (3, "stop", "4"),
        (3, "later", "5"),
        (8, "note", "6"),
    ]
    assert play(STEPS, messages)[1] == ["1", "3", "5", "6"]


def test_a_note_at_the_moment_of_the_end_is_read():
    assert (2, "read", "x") in play(STEPS, [(2, "note", "x")])[0] and play(
        [], [(0, "note", "x")]
    ) == ([], ["x"])
