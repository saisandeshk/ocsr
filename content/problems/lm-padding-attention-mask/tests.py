import numpy as np
from solution import generate


class Model:
    """Writes for each prompt what a table says, and keeps what it was asked."""

    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, ids, mask):
        assert ids.shape == mask.shape and mask.dtype == bool
        step = len(self.calls)
        self.calls.append((ids.copy(), mask.copy()))
        return np.array([a[step] if step < len(a) else 55 for a in self.answers])


def test_prompts_are_filled_up_on_the_left():
    model = Model([[9], [9]])
    generate(model, [[1, 2, 3], [4]], end=9, longest=5, pad=0)
    ids, mask = model.calls[0]
    assert ids.tolist() == [[1, 2, 3], [0, 0, 4]]
    assert mask.tolist() == [[True] * 3, [False, False, True]]


def test_an_answer_ends_before_its_end_token():
    assert generate(
        Model([[5, 6, 9], [7, 9]]), [[1], [2]], end=9, longest=10, pad=0
    ) == [[5, 6], [7]]


def test_an_answer_that_ended_gets_nothing_more():
    # After its end, the model goes on talking in the first row
    model = Model([[9, 3, 4, 9], [5, 6, 7, 9]])
    assert generate(model, [[1], [2]], end=9, longest=10, pad=0) == [[], [5, 6, 7]]


def test_the_row_of_a_finished_answer_is_filler():
    model = Model([[9, 3, 4], [5, 6, 9]])
    generate(model, [[1], [2]], end=9, longest=10, pad=8)
    ids, mask = model.calls[2]
    assert ids[1].tolist() == [2, 5, 6] and mask[1].all()
    assert mask[0].tolist() == [True, False, False]
    assert ids[0, 1:].tolist() == [8, 8]


def test_the_model_is_not_asked_after_the_last_end():
    model = Model([[4, 9], [9]])
    generate(model, [[1], [2]], end=9, longest=10, pad=0)
    assert len(model.calls) == 2


def test_the_longest_answer_is_cut_off():
    model = Model([[1, 2, 3, 4, 5], [6, 9]])
    assert generate(model, [[1], [2]], end=9, longest=3, pad=0) == [[1, 2, 3], [6]]
    assert len(model.calls) == 3


def test_filler_can_also_be_a_real_token():
    model = Model([[0, 0, 9], [3, 0, 0, 9]])
    assert generate(model, [[0, 0], [0]], end=9, longest=10, pad=0) == [
        [0, 0],
        [3, 0, 0],
    ]
    assert model.calls[0][1].tolist() == [[True, True], [False, True]]
    assert model.calls[1][1].tolist() == [[True, True, True], [False, True, True]]


def test_the_filler_may_be_the_end_token_itself():
    # Many models have no filler of their own and use the end token for it
    assert generate(
        Model([[9], [5, 6, 9]]), [[1], [2, 3]], end=9, longest=10, pad=9
    ) == [[], [5, 6]]


def test_the_prompts_stay_as_they_were():
    prompts = [[1, 2], [3]]
    generate(Model([[4, 9], [5, 9]]), prompts, end=9, longest=4, pad=0)
    assert prompts == [[1, 2], [3]]
