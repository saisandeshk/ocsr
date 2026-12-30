from _load import load_solution

mod = load_solution(__file__)
choose, enough = mod.choose, mod.enough

TOOLS = {
    "a": "red apple in a box",
    "b": "green apple in a box",
    "c": "red car in a garage",
    "d": "blue car in a garage",
}


def test_a_rare_word_beats_a_frequent_one():
    assert choose("green box", TOOLS, 4) == ["b", "a"] and choose(
        "the blue one", TOOLS, 4
    ) == ["d"]


def test_words_that_everybody_has_count_nothing():
    assert choose("what is in a house", TOOLS, 4) == [] and choose("", TOOLS, 3) == []


def test_a_word_of_more_than_half_still_counts_a_little():
    tools = {"a": "red file", "b": "blue file", "c": "file", "d": "box", "e": "car"}
    assert choose("file", tools, 5) == ["a", "b", "c"]


def test_equal_scores_keep_the_order_of_the_tools():
    assert choose("car or apple?", TOOLS, 4) == ["a", "b", "c", "d"] and choose(
        "red", TOOLS, 1
    ) == ["a"]


def test_two_words_add_up():
    assert choose("a red car", TOOLS, 4) == ["c", "a", "d"]


def test_a_word_counts_once_and_capitals_do_not_matter():
    # Twice "apple" does not make up for "blue", which only one tool has.
    assert choose("Apple, APPLE, blue!", TOOLS, 4) == ["d", "a", "b"]


def test_the_name_of_a_tool_is_no_description():
    assert choose(
        "send mail", {"send_mail": "write to somebody", "x": "send a parcel"}, 2
    ) == ["x"]


def test_how_many_are_enough():
    assert (
        enough([("green", "b")], TOOLS) == 1
        and enough([("green", "b"), ("car", "d")], TOOLS) == 2
    )
    assert enough([("red car", "d")], TOOLS) == 3 and enough([], TOOLS) == 0


def test_a_tool_that_is_never_found():
    assert enough([("green", "b"), ("vehicle", "c")], TOOLS) is None


def test_two_hundred_tools_are_searched():
    tools = {
        f"t{i}": f"does the thing number {i} for group {i % 7}" for i in range(200)
    }
    assert choose("the thing number 123", tools, 5) == ["t123"]
    # Number 10 is in group 3 itself. The next best is the first one of that group.
    assert choose("something for group 3, number 10", tools, 2) == ["t10", "t3"]
