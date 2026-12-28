import numpy as np

from _load import load_solution

_module = load_solution(__file__)
advance = _module.advance
allowed_token_ids = _module.allowed_token_ids
mask_logits = _module.mask_logits

NUMBER = {("whole", "."): "point"}
for _d in "0123456789":
    NUMBER |= {
        ("start", _d): "whole",
        ("whole", _d): "whole",
        ("point", _d): "part",
        ("part", _d): "part",
    }


def test_a_token_is_read_character_by_character():
    assert advance(NUMBER, "start", "3") == "whole"
    assert advance(NUMBER, "start", "3.14") == "part"
    assert advance(NUMBER, "whole", ".") == "point"


def test_one_wrong_character_anywhere_is_enough():
    assert advance(NUMBER, "start", "x1") is None
    assert advance(NUMBER, "start", "1x") is None
    assert advance(NUMBER, "start", "1x1") is None
    assert advance(NUMBER, "part", "5.") is None


def test_an_empty_token_leaves_the_state():
    assert advance(NUMBER, "point", "") == "point"


def test_what_is_allowed_depends_on_the_state():
    vocab = ["3", ".1", "4.", "1.2.3", "pi", ".", "007"]
    assert allowed_token_ids(NUMBER, "start", vocab) == [0, 2, 6]
    assert allowed_token_ids(NUMBER, "whole", vocab) == [0, 1, 2, 5, 6]
    assert allowed_token_ids(NUMBER, "point", vocab) == [0, 6]


def test_an_empty_token_is_never_allowed():
    assert allowed_token_ids(NUMBER, "whole", ["", "1", ""]) == [1]


def test_a_state_can_have_the_number_0():
    # Between 0 and 1 back and forth: a, b, a, b.
    machine = {(0, "a"): 1, (1, "b"): 0}
    assert advance(machine, 0, "ab") == 0
    assert advance(machine, 1, "ba") == 1
    assert allowed_token_ids(machine, 0, ["ab", "ba", "aba", "aa"]) == [0, 2]


def test_the_mask_keeps_what_is_allowed():
    got = mask_logits(np.array([1.0, 2.0, 3.0]), [2, 0])
    assert np.array_equal(got, [1.0, -np.inf, 3.0])


def test_the_mask_takes_whole_numbers():
    assert np.array_equal(
        mask_logits(np.array([4, 5, 6]), [1]), [-np.inf, 5.0, -np.inf]
    )


def test_the_scores_are_left_as_they_were():
    logits = np.array([1.0, 2.0, 3.0])
    mask_logits(logits, [1])
    assert np.array_equal(logits, [1.0, 2.0, 3.0])


def test_with_the_mask_every_text_is_a_number():
    vocab = [*"0123456789.-ab", "12", "3.", ".5", "1.2.3", "4a", ""]
    end = len(vocab)
    rng = np.random.default_rng(0)
    for _ in range(200):
        text, state = "", "start"
        while len(text) < 30:
            allowed = allowed_token_ids(NUMBER, state, vocab) + (
                [end] if state in ("whole", "part") else []
            )
            z = mask_logits(rng.normal(size=end + 1), allowed)
            p = np.exp(z - z.max())
            pick = int(rng.choice(end + 1, p=p / p.sum()))
            if pick == end:
                break
            text += vocab[pick]
            state = advance(NUMBER, state, vocab[pick])
        assert state is not None
        if state != "point":
            float(text)


def test_a_choice_between_two_words():
    machine = {}
    for word in ("yes", "yeah", "no"):
        for i, char in enumerate(word):
            machine[word[:i], char] = word[: i + 1]
    vocab = ["ye", "n", "s", "ah", "yes", "o", "y"]
    assert allowed_token_ids(machine, "", vocab) == [0, 1, 4, 6]
    assert allowed_token_ids(machine, "ye", vocab) == [2, 3]
    assert advance(machine, "", "yeah") == "yeah"
