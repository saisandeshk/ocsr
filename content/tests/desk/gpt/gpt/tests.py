import importlib.util
import json
import os
import shutil
import subprocess

import pytest
import torch
from torch.nn import functional as F

PROGRAM = json.loads(os.environ["PROGRAM"])
torch.set_num_threads(2)


@pytest.fixture(scope="module")
def mine():
    """The reader's file, as a module."""
    spec = importlib.util.spec_from_file_location("gpt", os.environ["SOURCE"])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_windows_have_the_length_they_should_have(mine):
    asked, answers = mine.windows(torch.arange(50), 3, 8)
    assert tuple(asked.shape) == (3, 8), "the shape of the first tensor"
    assert tuple(answers.shape) == (3, 8), "the shape of the second tensor"


def test_the_answer_at_every_place_is_the_piece_that_comes_next(mine):
    torch.manual_seed(0)
    asked, answers = mine.windows(torch.arange(100, 150), 4, 8)
    assert len(asked), "there are no windows"
    for row, after in zip(asked.tolist(), answers.tolist()):
        assert row == list(range(row[0], row[0] + 8)), "a window is a stretch of the text as it stands there"
        assert after == [n + 1 for n in row]


def test_windows_begin_at_every_place_where_there_is_room(mine):
    torch.manual_seed(0)
    asked, _ = mine.windows(torch.arange(10), 400, 4)
    assert sorted(set(asked[:, 0].tolist())) == [0, 1, 2, 3, 4, 5], "10 pieces, 4 in a window and one after it"


def some(places=6, numbers=16):
    torch.manual_seed(0)
    return (torch.randn(2, 3, places, numbers) for _ in "qkv")


def test_when_all_fit_equally_well_a_place_gets_the_mean_up_to_itself(mine):
    q, k, v = some()
    got = mine.attend(q * 0, k, v)
    assert torch.allclose(got[..., 0, :], v[..., 0, :], atol=1e-5), "the first place has only itself to look at"
    mean = v.cumsum(-2) / torch.arange(1.0, 7)[:, None]
    assert torch.allclose(got, mean, atol=1e-5), "the shares that a place gives to the others must add up to 1"


def test_no_place_sees_what_comes_later(mine):
    q, k, v = some()
    before = mine.attend(q, k, v)
    k[..., -1, :], v[..., -1, :] = 5.0, -5.0
    after = mine.attend(q, k, v)
    assert torch.allclose(before[..., :-1, :], after[..., :-1, :]), "the last place was changed, and earlier ones noticed"
    assert not torch.allclose(before[..., -1, :], after[..., -1, :]), "the last place should have noticed"


def test_a_place_looks_most_at_the_one_that_fits_best(mine):
    k = torch.eye(4)[None, None] * 20
    v = torch.arange(4.0)[None, None, :, None]
    q = k[:, :, [0, 0, 2, 1]]
    assert mine.attend(q, k, v).flatten().tolist() == pytest.approx([0, 0, 2, 1], abs=0.01), "which place each one looked at"


def test_the_scores_are_divided_by_the_root_of_the_length(mine):
    q, k, v = some(numbers=64)
    want = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    assert torch.allclose(mine.attend(q, k, v), want, atol=1e-4), "with 64 numbers the shares are not what they should be"


def test_a_floor_adds_to_x_what_it_finds_and_what_it_thinks_of_that(mine):
    torch.manual_seed(0)
    floor = mine.Floor().eval()
    with torch.no_grad():
        for p in floor.parameters():
            p.mul_(1.5)
        x = torch.randn(2, 5, mine.WIDE)
        got, found = floor(x), floor.look(floor.norm1(x))
        assert not torch.allclose(got, x, atol=1e-4), "x came out as it went in"
        assert not torch.allclose(got, x + floor.look(x) + floor.think(x + floor.look(x)), atol=1e-4), "the norms were left out"
        old = x + found + floor.think(floor.norm2(x))
        assert not torch.allclose(got, old, atol=1e-4), "think was given the x from before look"
        new = floor.think(floor.norm2(found))
        assert not torch.allclose(got, found + new, atol=1e-4), "what look found took the place of x, and was not added to it"
        assert torch.allclose(got, x + found + floor.think(floor.norm2(x + found)), atol=1e-4)


def test_the_program_learns_a_small_text_and_goes_on_from_your_words(tmp_path):
    program = shutil.copy(os.environ["SOURCE"], tmp_path / "gpt.py")
    (tmp_path / "small.txt").write_text("the cat sat on the mat and the rat ran at the cat. " * 60)
    run = lambda *a: subprocess.run([PROGRAM[0], program, *a], cwd=tmp_path, capture_output=True, text=True, timeout=50)
    r = run("learn", "small.txt", "60")
    assert r.returncode == 0, r.stderr[-600:]
    wavers = [int(l.split(" between ")[1].split()[0]) for l in r.stdout.splitlines() if l.startswith("===")]
    assert len(wavers) == 4
    assert wavers[-1] <= 2 < wavers[0], "it should have learned these ten words by the end"
    r = run("write", "the rat ", "0.1")  # so cold that chance has no say
    assert r.returncode == 0, r.stderr[-600:]
    assert r.stdout.startswith("the rat ran at the cat."), "how it goes on from: the rat"
