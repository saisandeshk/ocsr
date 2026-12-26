import collections
import importlib.util
import json
import os
import subprocess

import pytest
import torch
from torch import nn
from torch.nn import functional as F

PROGRAM = json.loads(os.environ["PROGRAM"])
torch.set_num_threads(2)


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("learn", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_place_is_a_question(mine):
    asked, answers = mine.questions(torch.tensor([5, 6, 7, 8]), 2)
    assert asked.tolist() == [[5, 6], [6, 7]]
    assert answers.tolist() == [7, 8]


def test_the_last_letter_is_an_answer_and_no_question(mine):
    asked, answers = mine.questions(torch.arange(100), 8)
    assert (len(asked), len(answers)) == (92, 92)
    assert asked[-1].tolist() == list(range(91, 99))
    assert answers[-1] == 99


def test_a_step_says_how_wrong_it_was_before(mine):
    torch.manual_seed(0)
    net, x, y = nn.Linear(3, 4), torch.randn(20, 3), torch.randint(4, (20,))
    before = F.cross_entropy(net(x), y).item()
    said = mine.step(net, torch.optim.SGD(net.parameters(), lr=0.1), x, y)
    kind = type(said).__name__
    assert isinstance(said, float), f"step gave a {kind} and not an ordinary number. Of a tensor, .item() makes one"
    assert said == pytest.approx(before, abs=1e-5)


def test_two_steps_change_its_numbers_as_two_steps_down_the_slope_do(mine):
    torch.manual_seed(0)
    x, y = torch.randn(20, 3), torch.randint(4, (20,))
    net = nn.Linear(3, 4)
    w, b = net.weight.detach().clone().requires_grad_(), net.bias.detach().clone().requires_grad_()
    optimizer = torch.optim.SGD(net.parameters(), lr=0.5)
    for i in range(2):
        mine.step(net, optimizer, x, y)
        slopes = torch.autograd.grad(F.cross_entropy(x @ w.T + b, y), (w, b))
        w, b = ((p - 0.5 * g).detach().requires_grad_() for p, g in zip((w, b), slopes))
        assert torch.allclose(net.weight, w, atol=1e-5), f"after step {i + 1} its numbers are not where the slope leads"


def test_with_many_steps_it_learns_the_answers(mine):
    torch.manual_seed(0)
    x, y = torch.randint(10, (30, 4)), torch.randint(10, (30,))
    net = nn.Sequential(nn.Embedding(10, 8), nn.Flatten(), nn.Linear(32, 64), nn.Tanh(), nn.Linear(64, 10))
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.01)
    for _ in range(200):
        mine.step(net, optimizer, x, y)
    assert F.cross_entropy(net(x), y).item() < 0.2


class Fixed(nn.Module):
    """Gives the same chances whatever it is asked, and remembers what it was asked."""

    def __init__(self, *chances):
        super().__init__()
        self.scores, self.asked = torch.tensor(chances).log() + 3, []

    def forward(self, x):
        self.asked.append(x.tolist())
        return self.scores.expand(len(x), -1)


def test_it_goes_on_from_the_start_and_stops_at_the_length(mine):
    text = mine.write(Fixed(0.5, 0.5), [0, 1, 0], 40, 3)
    assert list(text[:3]) == [0, 1, 0]
    assert len(text) == 40


def test_it_looks_at_the_last_letters_each_time(mine):
    net = Fixed(0.5, 0.5)
    torch.manual_seed(0)
    text = list(mine.write(net, [0, 1, 1], 20, 3))
    assert net.asked == [[text[i : i + 3]] for i in range(17)]


def test_each_letter_is_drawn_by_its_chance(mine):
    torch.manual_seed(0)
    drawn = collections.Counter(mine.write(Fixed(0.7, 0.2, 0.1), [0, 0], 4002, 2)[2:])
    for letter, chance in enumerate((0.7, 0.2, 0.1)):
        assert drawn[letter] / 4000 == pytest.approx(chance, abs=0.04), f"letter {letter} has a chance of {chance}"


def test_the_program_learns_a_small_text(tmp_path):
    (tmp_path / "small.txt").write_text("the cat sat on the mat and the rat ran at the cat. " * 40)
    r = subprocess.run([*PROGRAM, "small.txt", "600"], cwd=tmp_path, capture_output=True, text=True, timeout=50)
    assert r.returncode == 0, r.stderr[-600:]
    wavers = [float(l.split(" between ")[1].split()[0]) for l in r.stdout.splitlines() if l.startswith("===")]
    assert len(wavers) == 5, "it says five times how far it is"
    assert wavers[-1] < 1.5 < wavers[0], "it should have learned these ten words by the end"
