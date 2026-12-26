import collections
import importlib.util
import os

import pytest
import torch
from torch import nn

torch.set_num_threads(2)
ASK, ANSWER, END, SKIP = 0, 1, 2, -100


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("answer", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_row_has_the_question_and_the_answer_between_their_signs(mine):
    assert list(mine.template([7, 8], [9, 5, 6])) == [ASK, 7, 8, ANSWER, 9, 5, 6, END]


def test_without_an_answer_the_row_ends_where_the_answer_would_begin(mine):
    assert list(mine.template([7, 8])) == [ASK, 7, 8, ANSWER]


ROW = [ASK, 7, 8, ANSWER, 9, 5, 6, END]


def test_the_network_is_shown_all_but_the_last_piece(mine):
    shown, wanted = mine.lesson(ROW)
    assert shown.tolist() == ROW[:-1]
    assert len(wanted) == len(shown), "every place that it is shown has something that it should say"


def test_the_question_does_not_count(mine):
    wanted = mine.lesson(ROW)[1].tolist()
    assert wanted[:3] == [SKIP] * 3, "what it should say at the first three places, where the question still goes on"


def test_the_whole_answer_counts_from_its_first_piece_to_the_end_sign(mine):
    wanted = mine.lesson(ROW)[1].tolist()
    assert wanted[3:4] == [9], "what it should say at the place of ANSWER"
    assert wanted[4:-1] == [5, 6]
    assert wanted[-1:] == [END], "what it should say at the last piece of the answer"


class Fixed(nn.Module):
    """Says what it was told to say, one piece after another, and remembers what it was shown."""

    def __init__(self, *says):
        super().__init__()
        self.says, self.shown = iter(says), []

    def forward(self, x):
        self.shown.append(x.tolist())
        piece = next(self.says, None)
        if piece is None:
            pytest.fail("The network had said END, and was asked again.", pytrace=False)
        scores = torch.zeros(1, x.shape[1], 12)
        scores[0, -1, piece] = 99
        return scores


def test_the_reply_is_the_answer_without_the_signs(mine):
    assert list(mine.reply(Fixed(9, 5, END, 6, 6), [7, 8])) == [9, 5]


def test_it_is_asked_with_the_template_and_with_what_it_has_said(mine):
    net = Fixed(9, 5, END)
    mine.reply(net, [7, 8])
    begin = [ASK, 7, 8, ANSWER]
    assert net.shown == [[begin], [begin + [9]], [begin + [9, 5]]]


def test_it_is_stopped_when_there_is_no_more_room(mine):
    assert list(mine.reply(Fixed(*[9] * 50), [7, 8], most=10)) == [9] * 6, "4 pieces of the question, and 10 in all"


class Even(nn.Module):
    """Gives 4 and 5 their chances, whatever it is shown."""

    def forward(self, x):
        return torch.tensor([0, 0, 0, 0, 0.8, 0.2]).log().clamp(min=-99).expand(1, x.shape[1], -1)


def test_each_piece_is_drawn_by_its_chance(mine):
    torch.manual_seed(0)
    drawn = collections.Counter(mine.reply(Even(), [3], most=1003, temperature=1.0))
    assert drawn[4] / 1000 == pytest.approx(0.8, abs=0.05), "the share of a piece with the chance 0.8"


class Small(nn.Module):
    """A small network that remembers what it has read."""

    def __init__(self):
        super().__init__()
        self.piece, self.memory, self.score = nn.Embedding(30, 32), nn.GRU(32, 64, batch_first=True), nn.Linear(64, 30)

    def forward(self, x):
        return self.score(self.memory(self.piece(x))[0])


def test_a_small_network_learns_ten_answers_from_it(mine):
    torch.manual_seed(0)
    net = Small()
    rows = [mine.template([10 + i], [20 + i] * (1 + i % 3)) for i in range(10)]
    optimizer = torch.optim.AdamW
    try:
        torch.optim.AdamW = lambda p, lr: optimizer(p, lr=0.01)
        mine.tune(net, rows, 120)
    finally:
        torch.optim.AdamW = optimizer
    got = [list(mine.reply(net, [10 + i], most=12, temperature=0.1)) for i in range(10)]
    assert got == [[20 + i] * (1 + i % 3) for i in range(10)]
