import numpy as np

from _load import load_solution

mod = load_solution(__file__)
energy, leapfrog, sample, worth = mod.energy, mod.leapfrog, mod.sample, mod.worth


def bent(x):
    """The logarithm of a density in the shape of a banana."""
    return -0.5 * x[0] ** 2 - 2 * (x[1] - x[0] ** 2) ** 2


def bent_grad(x):
    inner = x[1] - x[0] ** 2
    return np.array([-x[0] + 8 * x[0] * inner, -4 * inner])


def test_the_energy_is_height_plus_motion():
    x, p = np.array([1.0, 3.0]), np.array([2.0, -1.0])
    got = energy(bent, x, p)
    assert type(got) is float and abs(got - (0.5 + 8 + 2.5)) < 1e-12


def test_one_step_of_the_leapfrog_by_hand():
    x, p = np.array([1.0]), np.array([0.5])
    got = leapfrog(lambda x: -x, x, p, step=0.2, count=1)
    np.testing.assert_allclose(got[0], [1.08], atol=1e-12)
    np.testing.assert_allclose(got[1], [0.4 - 0.108], atol=1e-12)
    assert x == [1.0] and p == [0.5]


def test_many_steps_are_one_step_after_the_other():
    x, p = np.array([0.3, -0.2]), np.array([1.0, 0.4])
    calls = []

    def grad(x):
        calls.append(1)
        return bent_grad(x)

    got = leapfrog(grad, x, p, 0.1, 7)
    assert len(calls) == 8
    for _ in range(7):
        x, p = leapfrog(bent_grad, x, p, 0.1, 1)
    np.testing.assert_allclose(got, (x, p), atol=1e-12)


def test_the_way_back_leads_to_the_beginning():
    x, p = np.array([0.5, 1.0]), np.array([-1.0, 2.0])
    end, momentum = leapfrog(bent_grad, x, p, 0.05, 60)
    assert np.linalg.norm(end - x) > 0.2
    back, turned = leapfrog(bent_grad, end, -momentum, 0.05, 60)
    np.testing.assert_allclose(back, x, atol=1e-9)
    np.testing.assert_allclose(turned, -p, atol=1e-9)


def test_half_the_step_gives_a_quarter_of_the_error():
    x, p = np.array([0.5, 1.0]), np.array([-1.0, 0.7])
    before, errors = energy(bent, x, p), []
    for step, count in ((0.04, 25), (0.02, 50), (0.01, 100)):
        errors.append(
            abs(energy(bent, *leapfrog(bent_grad, x, p, step, count)) - before)
        )
    assert 3.5 < errors[0] / errors[1] < 4.5 and 3.5 < errors[1] / errors[2] < 4.5


def test_volume_stays_the_same():
    start = np.array([0.5, 1.0, -1.0, 0.7])

    def move(v):
        return np.concatenate(leapfrog(bent_grad, v[:2], v[2:], 0.1, 10))

    columns = [(move(start + e) - move(start - e)) / 2e-5 for e in 1e-5 * np.eye(4)]
    assert abs(np.linalg.det(columns) - 1) < 1e-6


def test_the_draws_come_in_the_order_of_the_page():
    P = np.array([[2.0, -1.2], [-1.2, 1.0]])

    def ridge(x):
        return -0.5 * x @ P @ x

    start = np.array([1.0, -1.0])
    places, accepted = sample(
        ridge, lambda x: -P @ x, start, 1.0, 4, 200, np.random.default_rng(3)
    )
    rng, x, moved, right = np.random.default_rng(3), start, 0, []
    for _ in range(200):
        p = rng.normal(size=2)
        new, q = x, p
        for _ in range(4):
            q = q - 0.5 * P @ new
            new = new + q
            q = q - 0.5 * P @ new
        change = ridge(new) - q @ q / 2 - ridge(x) + p @ p / 2
        if np.log(rng.random()) < change:
            x, moved = new, moved + 1
        right.append(x)
    assert places.shape == (200, 2) and 0.3 < accepted < 0.99
    np.testing.assert_allclose(places, right, atol=1e-8)
    assert accepted == moved / 200


def test_a_ball_that_flies_away_is_refused():
    def steep(x):
        return -float((x**4).sum())

    start = np.array([1.0, 2.0])
    with np.errstate(all="ignore"):
        places, accepted = sample(
            steep, lambda x: -4 * x**3, start, 5.0, 20, 10, np.random.default_rng(0)
        )
    assert accepted == 0 and (places == start).all() and start.tolist() == [1, 2]


def test_fifty_dimensions_with_different_widths():
    width = np.linspace(0.6, 1.0, 50)
    places, accepted = sample(
        lambda x: -0.5 * ((x / width) ** 2).sum(), lambda x: -x / width**2,
        np.zeros(50), 0.1, 12, 1500, np.random.default_rng(4),
    )  # fmt: skip
    assert accepted > 0.5
    np.testing.assert_allclose(places[100:].std(axis=0) / width, 1, atol=0.15)
    assert abs(places[100:].mean(axis=0) / width).max() < 0.2
    assert worth(places[100:, -1]) > 300
