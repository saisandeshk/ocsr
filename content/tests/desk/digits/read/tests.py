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
    spec = importlib.util.spec_from_file_location("read", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Down:
    """The least that an optimizer has to do."""

    def __init__(self, net, lr):
        self.numbers, self.lr = list(net.parameters()), lr

    def zero_grad(self, set_to_none=True):
        for p in self.numbers:
            p.grad = None

    def step(self):
        for p in self.numbers:
            p.data -= self.lr * p.grad


def some_pictures(n):
    torch.manual_seed(0)
    return torch.randint(17, (n, 64)).float() + torch.arange(n)[:, None], torch.arange(n) % 10


def test_the_last_pictures_are_kept_back_and_the_others_are_not(mine):
    pictures, digits = some_pictures(50)
    x, y, new_x, new_y = mine.split(pictures, digits, 10)
    assert (len(x), len(new_x)) == (40, 10), "how many it learns from, and how many are kept back"
    assert y.tolist() == digits[:40].tolist()
    assert new_y.tolist() == digits[40:].tolist()


def test_the_pictures_to_learn_from_have_the_mean_0_and_the_spread_1(mine):
    x = mine.split(*some_pictures(50), 10)[0]
    assert x.mean().item() == pytest.approx(0, abs=0.01)
    assert x.std().item() == pytest.approx(1, abs=0.01)


def test_the_new_pictures_are_scaled_with_the_numbers_of_the_others(mine):
    pictures, digits = some_pictures(50)
    new = mine.split(pictures, digits, 10)[2]
    want = (pictures[40:] - pictures[:40].mean()) / pictures[:40].std()
    assert torch.allclose(new, want, atol=0.02), "mean and spread must come from the pictures it learns from"


class Watched(nn.Module):
    """A small network that remembers what it was shown, and whether it was learning then."""

    def __init__(self):
        super().__init__()
        self.line, self.drop, self.shown, self.learning = nn.Linear(3, 4), nn.Dropout(0.5), [], []

    def forward(self, x):
        self.shown.append(x[:, 0].int().tolist())
        self.learning.append(self.training)
        return self.line(self.drop(x))


def a_round(mine, net, n=10, size=4):
    torch.manual_seed(1)
    x, y = torch.randn(n, 3), torch.randint(4, (n,))
    x[:, 0] = torch.arange(n)
    return mine.one_round(net, Down(net, lr=0.001), x, y, size)


def test_a_round_shows_every_picture_once(mine):
    net = Watched()
    a_round(mine, net)
    assert sorted(i for some in net.shown for i in some) == list(range(10))
    assert sorted(map(len, net.shown)) == [2, 4, 4], "10 pictures, 4 at a time"


def test_each_round_has_an_order_of_its_own(mine):
    first, second = Watched(), Watched()
    a_round(mine, first, 40)
    x, y = torch.arange(40.0)[:, None].expand(-1, 3), torch.zeros(40, dtype=torch.long)
    mine.one_round(second, Down(second, lr=0.001), x, y, 4)
    assert sum(first.shown, []) != list(range(40)), "the pictures came in the order in which they lie"
    assert sum(first.shown, []) != sum(second.shown, [])


def test_a_round_changes_the_numbers_as_its_steps_down_the_slope_do(mine):
    torch.manual_seed(0)
    x, y = torch.randn(12, 3), torch.randint(4, (12,))
    x, y = x[:1].expand(12, -1), y[:1].expand(12)  # all pictures are the same, so the order does not matter
    net = nn.Linear(3, 4)
    w, b = net.weight.detach().clone().requires_grad_(), net.bias.detach().clone().requires_grad_()
    mine.one_round(net, Down(net, lr=0.5), x, y, 4)
    for _ in range(3):
        slopes = torch.autograd.grad(F.cross_entropy(x[:4] @ w.T + b, y[:4]), (w, b))
        w, b = ((p - 0.5 * g).detach().requires_grad_() for p, g in zip((w, b), slopes))
    assert torch.allclose(net.weight, w, atol=1e-5), "after three steps its numbers are not where the slopes lead"


def test_a_round_returns_the_mean_loss_of_all_pictures(mine):
    torch.manual_seed(0)
    net, x, y = nn.Linear(3, 4), torch.randn(10, 3) * 3, torch.randint(4, (10,))
    said = mine.one_round(net, Down(net, lr=0.0), x, y, 4)
    assert isinstance(said, float)
    assert said == pytest.approx(F.cross_entropy(net(x), y).item(), abs=1e-4), "10 pictures in handfuls of 4, 4 and 2, and each picture counts the same"


def test_right_is_the_share_it_reads_right(mine):
    net = nn.Identity()
    scores = torch.tensor([[0.1, 2.0, 0.3], [5.0, 1.0, 1.0], [0.0, 0.1, 0.2], [1.0, 0.0, 0.0]])
    assert mine.right(net, scores, torch.tensor([1, 0, 2, 2])) == pytest.approx(0.75)


def test_nothing_is_left_out_while_it_is_tested(mine):
    net = Watched()
    mine.right(net, torch.randn(5, 3), torch.zeros(5, dtype=torch.long))
    assert net.learning and not any(net.learning), "the network was still leaving out numbers when it was tested"


def test_it_leaves_out_again_when_it_goes_on_learning(mine):
    net = Watched()
    mine.right(net, torch.randn(5, 3), torch.zeros(5, dtype=torch.long))
    net.learning.clear()
    a_round(mine, net)
    assert net.learning and all(net.learning), "after a test, the next round left nothing out any more"


def test_the_program_reads_nine_of_ten_new_digits():
    r = subprocess.run(PROGRAM, capture_output=True, text=True, timeout=50)
    assert r.returncode == 0, r.stderr[-600:]
    last = [line.split() for line in r.stdout.splitlines() if line.split()[:1] == ["30"]]
    assert last, "the line of round 30 is missing"
    assert float(last[0][-1].rstrip("%")) > 88, "right on new ones after 30 rounds"
    assert float(last[0][-2].rstrip("%")) > 97, "right on those it learned from after 30 rounds"
