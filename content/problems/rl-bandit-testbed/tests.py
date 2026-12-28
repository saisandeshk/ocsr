import numpy as np

from _load import load_solution

mod = load_solution(__file__)
run = mod.run


def always(arm):
    return lambda wins, losses, rng: arm


def test_the_best_arm_costs_nothing():
    assert np.allclose(
        run(always(1), np.array([0.2, 0.9]), 5, np.random.default_rng(0)), 0
    )


def test_a_worse_arm_costs_the_same_in_each_round():
    got = run(always(0), np.array([0.2, 0.9, 0.5]), 4, np.random.default_rng(0))
    assert got.shape == (4,) and np.allclose(got, [0.7, 1.4, 2.1, 2.8])


def test_the_counts_are_those_before_the_round():
    seen = []

    def turns(wins, losses, rng):
        seen.append((wins.copy(), losses.copy()))
        return len(seen) % 3

    run(turns, np.array([1.0, 0.0, 1.0]), 7, np.random.default_rng(0))
    # The arms were 1, 2, 0, 1, 2, 0, 1; arm 1 never clicks and the others always do.
    assert all(w.shape == l.shape == (3,) for w, l in seen)
    assert np.array_equal(seen[0][0] + seen[0][1], [0, 0, 0])
    assert np.array_equal(seen[4][0], [1, 0, 1]) and np.array_equal(
        seen[4][1], [0, 2, 0]
    )
    assert np.array_equal(seen[6][0], [2, 0, 2]) and np.array_equal(
        seen[6][1], [0, 2, 0]
    )


def test_clicks_come_as_often_as_the_rate_says():
    last = {}

    def watch(wins, losses, rng):
        last["share"] = wins[0] / max(wins[0] + losses[0], 1)
        return 0

    run(watch, np.array([0.3, 0.1]), 5000, np.random.default_rng(2))
    assert abs(last["share"] - 0.3) < 0.03


def test_the_loss_does_not_depend_on_luck():
    rates = np.array([0.5, 0.6])
    a, b = (run(always(0), rates, 50, np.random.default_rng(i)) for i in (1, 2))
    assert np.allclose(a, b) and np.allclose(a, 0.1 * np.arange(1, 51))


def test_the_same_seed_gives_the_same_run():
    rates = np.array([0.4, 0.5, 0.7])
    a, b = (run(mod.thompson, rates, 200, np.random.default_rng(9)) for _ in range(2))
    assert np.array_equal(a, b)


def test_the_choice_and_the_click_come_from_one_generator():
    rates = np.array([0.5, 0.5, 0.9])
    rng, twin = np.random.default_rng(3), np.random.default_rng(3)
    got = run(lambda w, l, r: int(r.integers(3)), rates, 40, rng)
    want = []
    for _ in range(40):
        want.append(0.9 - rates[int(twin.integers(3))])
        twin.random()
    assert np.allclose(got, np.cumsum(want))


def test_thompson_flattens_and_greedy_does_not():
    rates = np.array([0.5, 0.6, 0.8])
    late = {}
    for name in ("greedy", "thompson"):
        runs = np.mean(
            [
                run(getattr(mod, name), rates, 600, np.random.default_rng(i))
                for i in range(30)
            ],
            axis=0,
        )
        late[name] = runs[-1] - runs[299]
    assert late["thompson"] < 0.5 * late["greedy"]


def test_the_rates_are_not_changed():
    rates = np.array([0.4, 0.5])
    run(always(0), rates, 5, np.random.default_rng(0))
    assert np.array_equal(rates, [0.4, 0.5])
