import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
patch_rows, recovery, patching_scan = (
    _module.patch_rows,
    _module.recovery,
    _module.patching_scan,
)


def _runs(T=4, d=3, seed=0):
    return np.random.default_rng(seed).normal(size=(2, T, d))


def test_two_rows_are_patched():
    clean, corrupt = np.arange(8.0).reshape(4, 2), -np.ones((4, 2))
    assert patch_rows(clean, corrupt, [0, 2]).tolist() == [
        [0, 1],
        [-1, -1],
        [4, 5],
        [-1, -1],
    ]


def test_no_row_and_all_rows():
    clean, corrupt = _runs()
    assert np.array_equal(patch_rows(clean, corrupt, []), corrupt)
    assert np.array_equal(patch_rows(clean, corrupt, [0, 1, 2, 3]), clean)


def test_the_scale_goes_from_corrupt_to_clean():
    assert recovery(5.0, 1.0, 1.0) == 0
    assert recovery(5.0, 1.0, 5.0) == 1
    assert recovery(5.0, 1.0, 2.0) == 0.25
    assert isinstance(recovery(np.float64(5), 1, 2), float)


def test_the_scale_works_when_the_clean_result_is_the_smaller_one():
    assert recovery(-3.0, 1.0, -2.0) == 0.75


def test_values_outside_the_scale_are_kept():
    assert recovery(2.0, 0.0, 3.0) == 1.5
    assert recovery(2.0, 0.0, -1.0) == -0.5


def test_equal_runs_have_nothing_to_recover():
    with pytest.raises(ValueError):
        recovery(2.0, 2.0, 3.0)
    clean, _ = _runs()
    with pytest.raises(ValueError):
        patching_scan(lambda acts: acts.sum(), clean, clean)


def test_a_sum_is_shared_out():
    # m = 1*a + 2*b + 1*c goes from 2 to 8, and the patches give 3, 5 and 4.
    weights = np.array([[1.0], [2.0], [1.0]])
    got = patching_scan(
        lambda acts: (weights * acts).sum(),
        np.array([[1.0], [2.0], [3.0]]),
        np.array([[0.0], [0.5], [1.0]]),
    )
    assert np.allclose(got, [1 / 6, 3 / 6, 2 / 6])


def test_the_one_position_that_the_model_reads():
    clean, corrupt = _runs(T=5)
    assert np.allclose(
        patching_scan(lambda acts: np.tanh(acts[3]).sum(), clean, corrupt),
        [0, 0, 0, 1, 0],
    )


def test_a_model_in_which_positions_work_together():
    clean, corrupt = _runs(seed=2)

    def model(acts):
        return float(np.prod(1 + np.tanh(acts.sum(axis=1))))

    got = patching_scan(model, clean, corrupt)
    assert got.shape == (4,)
    for t in range(4):
        rows = [clean[i] if i == t else corrupt[i] for i in range(4)]
        assert np.isclose(
            got[t],
            (model(np.stack(rows)) - model(corrupt)) / (model(clean) - model(corrupt)),
        )


def test_no_run_of_the_model_is_wasted():
    clean, corrupt = _runs(T=6)
    calls = []

    def model(acts):
        calls.append(1)
        return acts.sum()

    patching_scan(model, clean, corrupt)
    assert len(calls) == 6 + 2


def test_both_runs_stay_as_they_were():
    clean, corrupt = _runs()
    keep = clean.copy(), corrupt.copy()
    patch_rows(clean, corrupt, [1])
    patching_scan(lambda acts: acts.sum(), clean, corrupt)
    assert np.array_equal(clean, keep[0]) and np.array_equal(corrupt, keep[1])
