import subprocess
import sys
from pathlib import Path

from _load import load_solution

arm = load_solution(__file__).arm
PEOPLE = [f"p{i}" for i in range(6000)]


def test_the_answer_never_changes():
    assert [arm(p, "x", 0.7) for p in PEOPLE[:200]] == [
        arm(p, "x", 0.7) for p in PEOPLE[:200]
    ]


def test_nobody_and_everybody():
    assert {arm(p, "x", 0) for p in PEOPLE} == {None}
    assert {arm(p, "x", 1) for p in PEOPLE} == {"control", "treatment"}


def test_the_share_of_the_traffic_is_kept():
    for traffic in (0.1, 0.35, 0.8):
        inside = sum(arm(p, "x", traffic) is not None for p in PEOPLE) / len(PEOPLE)
        assert abs(inside - traffic) < 0.03


def test_both_sides_are_equally_large_at_every_traffic():
    for traffic in (0.2, 0.6, 1.0):
        sides = [arm(p, "x", traffic) for p in PEOPLE]
        share = sides.count("treatment") / (len(PEOPLE) - sides.count(None))
        assert abs(share - 0.5) < 0.05


def test_nobody_leaves_or_moves_when_the_traffic_grows():
    for p in PEOPLE[:2000]:
        sides = [arm(p, "x", t) for t in (0.05, 0.1, 0.3, 0.5, 0.9, 1.0)]
        inside = [s for s in sides if s is not None]
        assert len(set(inside)) == 1, f"{p} was on both sides: {sides}"
        assert sides[-len(inside) :] == inside, f"{p} fell out again: {sides}"


def test_two_experiments_are_independent():
    both = [(arm(p, "x", 1), arm(p, "y", 1)) for p in PEOPLE]
    for pair in [
        (a, b) for a in ("control", "treatment") for b in ("control", "treatment")
    ]:
        assert abs(both.count(pair) / len(PEOPLE) - 0.25) < 0.03


def test_who_is_let_in_does_not_depend_on_other_experiments():
    small = [(arm(p, "x", 0.5) is None, arm(p, "y", 0.5) is None) for p in PEOPLE]
    assert abs(small.count((True, True)) / len(PEOPLE) - 0.25) < 0.03


def test_another_program_gives_the_same_answer():
    here = Path(__file__).parent
    code = (
        "from solution import arm; print([arm(f'p{i}', 'x', 0.8) for i in range(40)])"
    )
    for seed in ("1", "2"):
        r = subprocess.run(
            [sys.executable, "-c", code],
            cwd=here,
            env={"PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
        )
        assert r.stdout.strip() == str([arm(p, "x", 0.8) for p in PEOPLE[:40]]), (
            r.stderr
        )
