import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
Run, save, load = mod.Run, mod.save, mod.load
X = np.random.default_rng(0).normal(size=(60, 4))
Y = X @ np.array([1.0, 2.0, -1.0, 0.0]) + np.random.default_rng(1).normal(size=60)


def after(run, steps):
    for _ in range(steps):
        run.step()
    return run


def test_the_saved_run_is_a_text_in_json():
    text = save(after(Run(X, Y, seed=3), 5))
    assert isinstance(text, str) and json.loads(text)


def test_the_weights_come_back_bit_for_bit():
    run = after(Run(X, Y, seed=3), 5)
    again = load(save(run), X, Y)
    assert np.array_equal(again.w, run.w) and again.w.dtype == run.w.dtype


def test_the_next_step_is_the_same():
    run = after(Run(X, Y, seed=3), 5)
    again = load(save(run), X, Y)
    assert np.array_equal(after(again, 1).w, after(run, 1).w)


def test_an_interrupted_run_ends_like_an_uninterrupted_one():
    whole = after(Run(X, Y, seed=4), 200)
    parts = Run(X, Y, seed=4)
    for steps in (1, 70, 0, 129):
        parts = load(save(after(parts, steps)), X, Y)
    assert np.array_equal(whole.w, parts.w) and parts.steps == 200


def test_saving_does_not_disturb_the_run():
    quiet, saved = after(Run(X, Y, seed=5), 10), after(Run(X, Y, seed=5), 10)
    save(saved)
    assert np.array_equal(after(quiet, 10).w, after(saved, 10).w)


def test_two_runs_from_one_text_do_not_share_anything():
    text = save(after(Run(X, Y, seed=6), 10))
    a, b = load(text, X, Y), load(text, X, Y)
    after(a, 25)
    assert np.array_equal(after(b, 25).w, a.w)


def test_it_goes_on_in_another_program(tmp_path):
    run = after(Run(X, Y, seed=7), 30)
    np.savez(tmp_path / "data.npz", X=X, y=Y)
    (tmp_path / "run.json").write_text(save(run))
    code = f"""
import numpy as np
from solution import load
d = np.load({str(tmp_path / "data.npz")!r})
run = load(open({str(tmp_path / "run.json")!r}).read(), d["X"], d["y"])
for _ in range(20):
    run.step()
print(run.w.tolist())
"""
    r = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).parent,
        capture_output=True,
        text=True,
    )
    assert r.stdout.strip() == str(after(run, 20).w.tolist()), r.stderr[-300:]
