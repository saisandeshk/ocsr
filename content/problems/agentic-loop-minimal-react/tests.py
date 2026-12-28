import pytest

from _load import load_solution

_module = load_solution(__file__)
run_react_loop, call_tool, run_agent = (
    _module.run_react_loop,
    _module.call_tool,
    _module.run_agent,
)

STEPS = [
    ("t1", "search", "tallest tower"),
    ("t2", "search", "its height"),
    ("t3", "finish", "828 m"),
]
SEEN = {("search", "tallest tower"): "Burj Khalifa", ("search", "its height"): "828 m"}


def _scripted(steps, lengths=None):
    """A model that says one step after the other and notes how much it was shown."""

    def model(trace):
        if lengths is not None:
            lengths.append(len(trace))
        return steps[len(trace)]

    return model


def test_a_replay_until_the_end():
    assert run_react_loop(STEPS, SEEN, 10) == [
        ("t1", "search", "tallest tower", "Burj Khalifa"),
        ("t2", "search", "its height", "828 m"),
        ("t3", "finish", "828 m", ""),
    ]


def test_a_replay_with_too_few_steps():
    assert run_react_loop(STEPS, SEEN, 1) == [
        ("t1", "search", "tallest tower", "Burj Khalifa")
    ]
    assert len(run_react_loop(STEPS, SEEN, 2)) == 2
    assert len(run_react_loop(STEPS, SEEN, 3)) == 3


def test_a_replay_ends_at_the_first_finish():
    steps = [STEPS[2], STEPS[0]]
    assert run_react_loop(steps, SEEN, 10) == [("t3", "finish", "828 m", "")]


def test_a_missing_observation_is_named():
    assert run_react_loop(STEPS[:1], {}, 5) == [
        ("t1", "search", "tallest tower", "NO_OBSERVATION_FOUND")
    ]


def test_finish_is_never_looked_up():
    assert run_react_loop(STEPS[2:], {("finish", "828 m"): "wrong"}, 5)[0][3] == ""
    called = []
    trace = run_agent(_scripted(STEPS[2:]), {"finish": called.append}, 5)
    assert trace == [("t3", "finish", "828 m", "")] and called == []


def test_a_tool_gets_the_input_and_gives_a_text():
    assert call_tool({"length": len, "upper": str.upper}, "upper", "abc") == "ABC"
    assert call_tool({"length": len, "upper": str.upper}, "length", "abc") == "3"


def test_an_exception_becomes_a_text():
    assert (
        call_tool({"number": int}, "number", "x")
        == "ERROR: ValueError: invalid literal for int() with base 10: 'x'"
    )
    assert call_tool({"page": {}.__getitem__}, "page", "7") == "ERROR: KeyError: '7'"


def test_an_unknown_tool_is_answered_with_the_known_ones():
    tools = {"search": str, "read": str}
    assert (
        call_tool(tools, "serch", "x")
        == "ERROR: no tool serch, there are: search, read"
    )


def test_an_error_inside_a_tool_is_not_an_unknown_tool():
    # A KeyError can come from the tool itself, and then its own message counts.
    assert (
        call_tool({"page": {}.__getitem__}, "page", "page") == "ERROR: KeyError: 'page'"
    )


def test_ctrl_c_still_stops_the_program():
    def stopped(_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        call_tool({"wait": stopped}, "wait", "")


def test_the_model_reads_what_the_tools_have_said():
    def model(trace):
        if len(trace) == 3:
            return "done", "finish", trace[-1][3]
        return "double it", "double", trace[-1][3] if trace else "1"

    trace = run_agent(model, {"double": lambda text: 2 * int(text)}, 10)
    assert [step[2] for step in trace] == ["1", "2", "4", "8"]
    assert [step[3] for step in trace] == ["2", "4", "8", ""]


def test_a_failing_tool_does_not_end_the_run():
    steps = [
        ("a", "number", "x"),
        ("b", "nothing", "x"),
        ("c", "number", "5"),
        ("d", "finish", "5"),
    ]
    trace = run_agent(_scripted(steps), {"number": int}, 10)
    assert [step[3][:6] for step in trace] == ["ERROR:", "ERROR:", "5", ""]


def test_the_live_loop_keeps_its_budget():
    lengths = []
    trace = run_agent(
        _scripted([("again", "echo", "x")] * 50, lengths), {"echo": str}, 4
    )
    assert len(trace) == 4 and lengths == [0, 1, 2, 3]
    assert run_agent(_scripted([]), {}, 0) == []


def test_a_finish_in_the_last_step_counts():
    steps = [("a", "echo", "x"), ("b", "finish", "x")]
    assert run_agent(_scripted(steps), {"echo": str}, 2)[-1] == ("b", "finish", "x", "")
