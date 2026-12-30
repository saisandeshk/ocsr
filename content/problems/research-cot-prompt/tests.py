import pytest
from solution import build_prompt

EXAMPLES = [
    ("q1", "s1.", "a1"),
    ("q2", "a much longer way to get there.", "a2"),
    ("q3", "s3.", "a3"),
]


def words(text):
    return len(text.split())


def test_without_examples_the_question_stands_alone():
    assert build_prompt([], "How many?", 100, words) == "Q: How many?\nA:"


def test_an_example_shows_the_steps_and_then_the_answer():
    assert (
        build_prompt(EXAMPLES[:1], "new", 100, words)
        == "Q: q1\nA: s1. The answer is a1.\n\nQ: new\nA:"
    )


def test_the_most_useful_example_stands_right_before_the_question():
    prompt = build_prompt(EXAMPLES, "new", 100, words)
    assert [line for line in prompt.split("\n") if line.startswith("Q")] == [
        "Q: q3",
        "Q: q2",
        "Q: q1",
        "Q: new",
    ]


def test_blocks_are_separated_by_one_empty_line():
    prompt = build_prompt(EXAMPLES, "new", 100, words)
    assert prompt.count("\n\n") == 3 and "\n\n\n" not in prompt


def test_an_example_that_is_too_long_is_skipped():
    # The question takes 3 words, the first and the third example 8 each,
    # the second one 14
    prompt = build_prompt(EXAMPLES, "new", 20, words)
    assert "q3" in prompt and "q1" in prompt and "q2" not in prompt


def test_a_budget_that_is_met_exactly_is_enough():
    full = build_prompt(EXAMPLES, "new", 1000, len)
    assert build_prompt(EXAMPLES, "new", len(full), len) == full
    assert len(build_prompt(EXAMPLES, "new", len(full) - 1, len)) < len(full)
    # The question alone takes 3 words.
    assert build_prompt(EXAMPLES, "new", 3, words) == "Q: new\nA:"


def test_the_whole_prompt_is_counted_with_its_empty_lines():
    # Counted by characters, the two line ends between the blocks matter
    block = "Q: q1\nA: s1. The answer is a1."
    alone = "Q: new\nA:"
    assert build_prompt(EXAMPLES[:1], "new", len(block) + len(alone) + 1, len) == alone
    assert (
        build_prompt(EXAMPLES[:1], "new", len(block) + len(alone) + 2, len)
        == f"{block}\n\n{alone}"
    )


def test_a_question_that_does_not_fit_is_an_error():
    with pytest.raises(ValueError):
        build_prompt(EXAMPLES, "a question of seven words in total", 8, words)


def test_the_examples_stay_as_they_were():
    examples = list(EXAMPLES)
    build_prompt(examples, "new", 100, words)
    assert examples == EXAMPLES
