"""Everything is measured in one process of its own, where PyTorch is loaded once. The tests look at what came out."""

import importlib.util
import json
import os
import subprocess
import sys
import traceback

import pytest


@pytest.fixture(scope="module")
def measured():
    python = json.loads(os.environ["PROGRAM"])[0]
    r = subprocess.run([python, __file__, os.environ["SOURCE"]], capture_output=True, text=True, timeout=50)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.splitlines()[-1])


@pytest.fixture
def got(measured, request):
    """What was measured for a test, or the error that came instead."""
    r = measured[request.node.name]
    if "error" in r:
        pytest.fail(r["error"], pytrace=False)
    return r["is"]


def test_every_picture_still_has_its_own_digit(got):
    assert got > 0.9, f"only {got:.0%} of the pictures have the same digit as the picture that looks most like them"


def test_no_new_picture_is_among_those_it_learns_from(got):
    assert got == 0, f"{got} of the 360 new pictures are also among those it learns from"


def test_all_pictures_are_used(got):
    x, y, new, new_y = got
    all_there = (x, y, new, new_y) == (1437, 1437, 360, 360)
    assert all_there, f"1437 pictures to learn from and 360 new ones, and here are {x} with {y} digits and {new} with {new_y}"


def test_before_the_first_step_it_is_no_worse_than_a_guess(got):
    assert got < 2.6, f"a guess among ten digits costs 2.30, and ten new networks begin at {got:.2f}"


def test_it_can_learn_ten_pictures_by_heart(got):
    assert got < 0.2, f"after 300 steps with the same ten pictures the loss is still {got:.2f}"


def test_a_step_uses_its_own_slopes_only(got):
    assert got == 0, f"step {got} went somewhere else than its own slopes lead"


def test_the_same_question_twice_has_the_same_answer(got):
    same = len(set(got)) == 1
    assert same, "the same question five times, and right were " + ", ".join(f"{share:.1%}" for share in got)


def test_it_leaves_out_again_when_it_goes_on_learning(got):
    assert got, "after a question, the next step left nothing out any more"


def test_in_the_end_it_reads_new_digits(got):
    assert got > 0.93, f"after 15 rounds it reads {got:.1%} of the new pictures right"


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


def measure(mine):
    import torch
    from torch import nn
    from torch.nn import functional as F

    torch.set_num_threads(2)
    torch.manual_seed(0)
    x, y, new, new_y = mine.load()

    def digits():
        far = torch.cdist(x[:600], x[:600]) + torch.eye(600) * 1e9
        return (y[:600][far.argmin(1)] == y[:600]).float().mean().item()

    def first():
        losses = []
        for seed in range(10):
            torch.manual_seed(seed)
            losses.append(F.cross_entropy(mine.network()(x), y).item())
        return sum(losses) / 10

    def by_heart():
        torch.manual_seed(0)
        net = mine.network()
        optimizer = mine.slopes_of(net)
        return [mine.step(net, optimizer, x[:10], y[:10]) for _ in range(300)][-1]

    def own_slopes():
        torch.manual_seed(0)
        a, b, net = torch.randn(20, 3), torch.randint(4, (20,)), nn.Linear(3, 4)
        w, c = net.weight.detach().clone().requires_grad_(), net.bias.detach().clone().requires_grad_()
        optimizer = Down(net, 0.5)
        for i in range(3):
            mine.step(net, optimizer, a, b)
            slopes = torch.autograd.grad(F.cross_entropy(a @ w.T + c, b), (w, c))
            w, c = ((p - 0.5 * g).detach().requires_grad_() for p, g in zip((w, c), slopes))
            if not torch.allclose(net.weight, w, atol=1e-5):
                return i + 1
        return 0

    def learning():
        class Watched(nn.Module):
            def __init__(self):
                super().__init__()
                self.line, self.learning = nn.Linear(64, 10), []

            def forward(self, x):
                self.learning.append(self.training)
                return self.line(x)

        net = Watched()
        mine.right(net, torch.randn(5, 64), torch.arange(5))
        net.learning.clear()
        mine.step(net, Down(net, 0.1), torch.randn(5, 64), torch.arange(5))
        return all(net.learning)

    def at_the_end():
        torch.manual_seed(0)
        net = mine.network()
        optimizer = mine.slopes_of(net)
        for _ in range(15):
            for some in torch.randperm(len(x)).split(32):
                mine.step(net, optimizer, x[some], y[some])
        return mine.right(net, new, new_y)

    net = mine.network()
    return {
        "test_every_picture_still_has_its_own_digit": digits,
        "test_no_new_picture_is_among_those_it_learns_from": lambda: int((torch.cdist(new, x).min(1).values < 1e-3).sum()),
        "test_all_pictures_are_used": lambda: [len(x), len(y), len(new), len(new_y)],
        "test_before_the_first_step_it_is_no_worse_than_a_guess": first,
        "test_it_can_learn_ten_pictures_by_heart": by_heart,
        "test_a_step_uses_its_own_slopes_only": own_slopes,
        "test_the_same_question_twice_has_the_same_answer": lambda: [mine.right(net, new, new_y) for _ in range(5)],
        "test_it_leaves_out_again_when_it_goes_on_learning": learning,
        "test_in_the_end_it_reads_new_digits": at_the_end,
    }


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("mend", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = {}
    for name, what in measure(module).items():
        try:
            results[name] = {"is": what()}
        except Exception:
            results[name] = {"error": traceback.format_exc(limit=-3)}
    print("\n" + json.dumps(results))
