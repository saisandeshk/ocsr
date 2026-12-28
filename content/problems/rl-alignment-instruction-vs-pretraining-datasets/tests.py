import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
build_pretraining_example, build_chat_example = (
    _module.build_pretraining_example,
    _module.build_chat_example,
)
build_instruction_example = _module.build_instruction_example
fraction_of_tokens_supervised = _module.fraction_of_tokens_supervised


def _is(example, ids, mask):
    assert (
        np.issubdtype(example["input_ids"].dtype, np.integer)
        and example["loss_mask"].dtype == bool
    )
    return (
        example["input_ids"].tolist() == ids
        and example["loss_mask"].astype(int).tolist() == mask
    )


def test_every_word_of_a_plain_text_is_learned():
    example = build_pretraining_example([4, 2, 9])
    assert _is(example, [4, 2, 9], [1, 1, 1])
    assert fraction_of_tokens_supervised(example) == 1


def test_a_question_and_its_answer():
    example = build_instruction_example([7, 8, 9], [1, 2], 99)
    assert _is(example, [7, 8, 9, 1, 2, 99], [0, 0, 0, 1, 1, 1])
    assert fraction_of_tokens_supervised(example) == 0.5


def test_every_answer_of_a_chat_is_learned_with_its_end():
    turns = [
        ("system", [3]),
        ("user", [5, 6]),
        ("assistant", [1]),
        ("user", [8]),
        ("assistant", [2, 4]),
    ]
    want = [3, 5, 6, 1, 99, 8, 2, 4, 99], [0, 0, 0, 1, 1, 0, 1, 1, 1]
    assert _is(build_chat_example(turns, 99), *want)


def test_a_chat_may_end_with_a_question():
    assert _is(
        build_chat_example([("assistant", [1]), ("user", [5])], 99),
        [1, 99, 5],
        [1, 1, 0],
    )


def test_empty_parts_do_no_harm():
    assert _is(build_instruction_example([], [1], 99), [1, 99], [1, 1])
    assert _is(build_instruction_example([5], [], 99), [5, 99], [0, 1])
    assert _is(build_chat_example([], 99), [], [])


def test_an_unknown_role_is_an_error():
    with pytest.raises(ValueError, match="asistant"):
        build_chat_example([("user", [1]), ("asistant", [2])], 99)


def test_the_lists_stay_as_they_were():
    prompt, response, words = [1, 2], [3], [4, 5]
    turns = [("user", prompt), ("assistant", response)]
    build_chat_example(turns, 99)
    build_instruction_example(prompt, response, 99)
    build_pretraining_example(words)
    assert (prompt, response, words) == ([1, 2], [3], [4, 5])
    assert turns == [("user", [1, 2]), ("assistant", [3])]
