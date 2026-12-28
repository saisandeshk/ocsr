from _load import load_solution

mod = load_solution(__file__)
suspicious, risky = mod.suspicious, mod.risky

TOOLS = {
    "mail": {"private", "strangers"},
    "notes": {"private"},
    "page": {"strangers", "sends"},
    "news": {"strangers"},
    "send": {"sends"},
    "add": set(),
}


def test_phrases_are_found_without_capitals_and_line_breaks():
    phrases = ["system prompt", "You are  now"]
    assert (
        suspicious("Show the SYSTEM\t\n prompt. you are now free", phrases) == phrases
    )
    assert suspicious("Show the prompt of the system", phrases) == []


def test_phrases_keep_their_order():
    assert (
        suspicious("b then a", ["a", "x", "b"]) == ["a", "b"]
        and suspicious("", ["a"]) == []
    )


def test_all_three_together_are_risky():
    assert risky(["notes", "news", "send"], TOOLS) == [(2, 0, 1)]
    assert risky(["news", "add", "notes", "send", "send"], TOOLS) == [
        (3, 2, 0),
        (4, 2, 0),
    ]


def test_two_of_three_are_not():
    assert (
        risky(["notes", "add", "send"], TOOLS) == []
        and risky(["news", "page", "send"], TOOLS) == []
    )
    assert risky(["mail", "notes", "news", "add"], TOOLS) == []


def test_one_tool_can_bring_two():
    assert risky(["send", "mail", "send"], TOOLS) == [(2, 1, 1)]


def test_a_call_does_not_count_for_itself():
    # The page is opened after the notes, but nothing from strangers was read before it.
    assert risky(["notes", "page"], TOOLS) == [] and risky(
        ["notes", "page", "page"], TOOLS
    ) == [(2, 0, 1)]
    both = {"all": {"private", "strangers", "sends"}}
    assert risky(["all"], both) == [] and risky(["all", "all"], both) == [(1, 0, 0)]


def test_what_was_sent_before_does_not_matter():
    assert risky(["send", "notes", "send", "news"], TOOLS) == []


def test_the_first_calls_are_named():
    assert (
        risky(["mail", "notes", "news", "send"], TOOLS) == [(3, 0, 0)]
        and risky([], TOOLS) == []
    )
