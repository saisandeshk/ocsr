from _load import load_solution

run = load_solution(__file__).run


def says(*what):
    """An agent that says these things in turn, and the last one again and again.

    It keeps the notes it has seen.
    """

    def agent(task, notes):
        agent.seen.append(notes)
        return what[min(len(agent.seen), len(what)) - 1]

    agent.seen = []
    return agent


def test_the_first_agent_can_answer():
    assert run({"a": says(("answer", "42"))}, "a", "t", 5) == ("answer", "42", ["a"])


def test_the_case_and_the_notes_go_on():
    b = says(("answer", "done"))
    agents = {"a": says(("handoff", "b", "for you")), "b": b}
    assert run(agents, "a", "t", 5) == ("answer", "done", ["a", "b"])
    assert b.seen == [[("a", "for you")]]


def test_the_same_handoff_again_is_a_circle():
    agents = {"a": says(("handoff", "b", "x")), "b": says(("handoff", "a", "y"))}
    assert run(agents, "a", "t", 50) == ("circle", "x", ["a", "b", "a"])


def test_the_same_agent_with_a_new_note_is_no_circle():
    a = says(("handoff", "b", "x"), ("handoff", "b", "and also z"))
    b = says(("handoff", "a", "what about z?"), ("answer", "fine"))
    assert run({"a": a, "b": b}, "a", "t", 50) == (
        "answer",
        "fine",
        ["a", "b", "a", "b"],
    )


def test_the_limit_counts_every_question():
    n = iter(range(99))
    agents = {"a": lambda t, notes: ("handoff", "a", f"again {next(n)}")}
    assert run(agents, "a", "t", 4) == ("limit", "", ["a"] * 4)


def test_a_circle_is_seen_at_the_last_question_too():
    agents = {"a": says(("handoff", "a", "me"))}
    assert run(agents, "a", "t", 2) == ("circle", "me", ["a", "a"])


def test_an_unknown_name_comes_back_as_a_note():
    a = says(("handoff", "nobody", "please"), ("answer", "then I do it"))
    assert run({"a": a}, "a", "t", 5) == ("answer", "then I do it", ["a", "a"])
    assert a.seen == [[], [("run", "there is no agent nobody")]]


def test_insisting_on_a_wrong_name_ends_at_the_limit():
    assert run({"a": says(("handoff", "nobody", "please"))}, "a", "t", 3) == (
        "limit",
        "",
        ["a"] * 3,
    )


def test_an_agent_cannot_rewrite_the_notes():
    def b(task, notes):
        notes.clear()
        return "handoff", "c", "new"

    c = says(("answer", "ok"))
    run({"a": says(("handoff", "b", "old")), "b": b, "c": c}, "a", "t", 5)
    assert c.seen == [[("a", "old"), ("b", "new")]]
