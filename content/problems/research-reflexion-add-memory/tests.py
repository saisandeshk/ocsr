from _load import load_solution

solve = load_solution(__file__).solve


def locks(*code):
    """An agent that has to find out a code number by number.

    Each failure says which place was wrong and what is right.
    """
    seen = []

    def act(task, lessons):
        seen.append(list(lessons))
        guess = ["?"] * len(code)
        for lesson in lessons:
            place, digit = lesson.split()
            guess[int(place)] = digit
        return "".join(guess)

    def check(guess):
        for i, digit in enumerate(code):
            if guess[i] != digit:
                return f"{i} {digit}"

    return act, check, lambda attempt, error: error, seen


def test_it_learns_one_place_after_the_other():
    act, check, reflect, seen = locks("7", "1", "4")
    assert solve("open", act, check, reflect, 10, 5) == (
        "714",
        4,
        ["0 7", "1 1", "2 4"],
    )
    assert seen == [[], ["0 7"], ["0 7", "1 1"], ["0 7", "1 1", "2 4"]]


def test_the_first_try_can_be_right():
    assert solve("t", lambda t, l: t, lambda a: None, None, 3, 3) == ("t", 1, [])


def test_a_short_memory_goes_around_in_a_circle():
    act, check, reflect, seen = locks("7", "1", "4")
    result, tries, lessons = solve("open", act, check, reflect, 9, 2)
    assert result is None and tries == 9 and len(lessons) == 2
    assert all(len(x) <= 2 for x in seen)


def test_the_oldest_lesson_goes_first():
    said = iter("abcde")
    got = solve(
        "t", lambda t, l: None, lambda a: "wrong", lambda a, e: next(said), 5, 3
    )
    assert got == (None, 5, ["c", "d", "e"])


def test_a_lesson_that_comes_again_moves_to_the_end():
    said = iter("abac")
    got = solve(
        "t", lambda t, l: None, lambda a: "wrong", lambda a, e: next(said), 4, 3
    )
    assert got == (None, 4, ["b", "a", "c"])


def test_the_lesson_of_the_last_try_is_kept():
    assert solve(
        "t", lambda t, l: 1, lambda a: "no", lambda a, e: f"{a} {e}", 1, 1
    ) == (None, 1, ["1 no"])


def test_the_agent_cannot_change_the_notebook():
    def act(task, lessons):
        lessons.clear()
        lessons.append("nonsense")
        return None

    said = iter("ab")
    assert solve("t", act, lambda a: "no", lambda a, e: next(said), 2, 5)[2] == [
        "a",
        "b",
    ]
