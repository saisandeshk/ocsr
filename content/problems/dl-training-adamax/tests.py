import numpy as np

from _load import load_solution

adamax_step = load_solution(__file__).adamax_step


def test_the_first_step_is_as_long_as_the_rate():
    g = np.array([5.0, -0.001, 300.0])
    w, m, u = adamax_step(np.zeros(3), g, np.zeros(3), np.zeros(3), 1, lr=0.1)
    assert np.allclose(w, [-0.1, 0.1, -0.1], atol=1e-5)
    assert np.allclose(m, 0.1 * g) and np.allclose(u, np.abs(g))


def test_a_later_step_by_hand():
    # m = 0.5 * 2 + 0.5 * 4 = 3, corrected by 1 - 0.25. u = max(0.9 * 10, 4) = 9.
    w, m, u = adamax_step(
        np.array([1.0]),
        np.array([4.0]),
        np.array([2.0]),
        np.array([10.0]),
        2,
        0.3,
        0.5,
        0.9,
        0.0,
    )
    assert np.allclose(m, 3) and np.allclose(u, 9) and np.allclose(w, 1 - 0.3 * 4 / 9)


def test_every_weight_has_its_own_maximum():
    _, _, u = adamax_step(
        np.zeros(3),
        np.array([1.0, -8.0, 0.0]),
        np.zeros(3),
        np.array([4.0, 4.0, 4.0]),
        9,
        beta2=0.5,
    )
    assert np.allclose(u, [2, 8, 2])


def test_many_steps_agree_with_the_largest_of_the_faded_past():
    rng = np.random.default_rng(0)
    w, m, u, grads = np.zeros((2, 3)), np.zeros((2, 3)), np.zeros((2, 3)), []
    want = w
    for t in range(1, 30):
        grads.append(rng.normal(size=(2, 3)) * np.exp(rng.normal(size=(2, 3))))
        w, m, u = adamax_step(
            w, grads[-1], m, u, t, lr=0.1, beta1=0.8, beta2=0.95, eps=0.0
        )
        age = np.arange(t - 1, -1, -1)
        weights = 0.8**age / (0.8**age).sum()
        largest = np.max([0.95**a * np.abs(g) for a, g in zip(age, grads)], axis=0)
        want = want - 0.1 * np.tensordot(weights, grads, 1) / largest
        assert np.allclose(w, want) and np.allclose(u, largest)


def test_no_step_is_much_longer_than_the_rate():
    rng = np.random.default_rng(1)
    w, m, u = np.zeros(500), np.zeros(500), np.zeros(500)
    for t in range(1, 200):
        new, m, u = adamax_step(
            w, rng.normal(size=500) * np.exp(2 * rng.normal(size=500)), m, u, t, lr=0.01
        )
        assert np.abs(new - w).max() <= 0.01 * 1.01
        w = new


def test_an_outlier_is_felt_for_thousands_of_steps():
    m, u, lengths = np.ones(1), np.ones(1), {}
    for t in range(1001, 5801):
        w, m, u = adamax_step(
            np.zeros(1), np.full(1, 100.0 if t == 1001 else 1.0), m, u, t, lr=1.0
        )
        lengths[t - 1001] = -w[0]
    assert lengths[1000] < 0.03 < 0.9 < lengths[4550] < 0.99 < lengths[4650]


def test_a_weight_without_any_gradient_stays():
    with np.errstate(all="raise"):
        w, m, u = adamax_step(
            np.array([1.0, 2.0]), np.zeros(2), np.zeros(2), np.zeros(2), 1
        )
    assert np.array_equal(w, [1, 2]) and not m.any() and not u.any()


def test_what_is_passed_in_stays():
    arrays = [np.full((2, 2), float(i)) for i in range(1, 5)]
    adamax_step(*arrays, 3)
    assert all((a == i).all() for i, a in enumerate(arrays, 1))
