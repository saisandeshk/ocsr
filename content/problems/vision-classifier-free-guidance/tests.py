import numpy as np

from _load import load_solution

mod = load_solution(__file__)
drop_condition, guided = mod.drop_condition, mod.guided


class Model:
    """Answers with 10 times the id plus the time, and remembers what it was asked."""

    def __init__(self):
        self.calls = []

    def __call__(self, x, t, ids):
        self.calls.append((x, t, ids))
        return x + 10.0 * ids[:, None] + t


def test_the_two_ends_of_the_scale():
    x, ids = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]), np.array([1, 2, 3])
    assert np.allclose(guided(Model(), ids, 9, 1)(x, 0), x + [[10], [20], [30]])
    assert np.allclose(guided(Model(), ids, 9, 0)(x, 0), x + 90)


def test_it_goes_beyond_the_answer_with_the_text():
    # From 50 without to 20 with: three times the way is 50 - 90.
    got = guided(Model(), np.array([2]), 5, 3)(np.zeros((1, 4)), 0)
    assert np.allclose(got, -40)


def test_the_network_is_called_once_with_both_halves():
    model, x, ids = (
        Model(),
        np.random.default_rng(0).normal(size=(3, 2)),
        np.array([4, 0, 1]),
    )
    guided(model, ids, 7, 2.5)(x, 12)
    assert len(model.calls) == 1
    seen, t, asked = model.calls[0]
    assert (
        np.array_equal(seen, np.concatenate([x, x]))
        and t == 12
        and asked.tolist() == [4, 0, 1, 7, 7, 7]
    )


def test_the_same_function_serves_every_step():
    model = Model()
    predict = guided(model, np.array([1, 1]), 0, 2)
    got = [predict(np.zeros((2, 1)), t) for t in (5, 3)]
    assert (
        np.allclose(got[0], 25)
        and np.allclose(got[1], 23)
        and [c[1] for c in model.calls] == [5, 3]
    )


def test_dropping_follows_the_numbers_of_the_generator():
    ids = np.array([3, 1, 4, 1, 5, 9, 2, 6])
    u = np.random.default_rng(1).random(8)
    got = drop_condition(ids, 0.4, 0, np.random.default_rng(1))
    assert got.tolist() == [
        0 if v < 0.4 else i for v, i in zip(u, ids)
    ] and np.issubdtype(got.dtype, np.integer)


def test_never_and_always():
    ids = np.arange(100)
    assert np.array_equal(drop_condition(ids, 0.0, 7, np.random.default_rng(2)), ids)
    assert (drop_condition(ids, 1.0, 7, np.random.default_rng(2)) == 7).all()


def test_guidance_moves_the_pictures_and_makes_them_alike():
    bars = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))
    noise, results = np.random.default_rng(3).normal(size=(2000, 1)), []
    for w in (1, 3, 6):
        predict = guided(mod.two_classes(bars), np.zeros(2000, int), 2, w)
        results.append(mod.ddim_sample(predict, noise, 60, bars))
    means, spreads = [x.mean() for x in results], [x.std() for x in results]
    assert abs(means[0] + 1) < 0.05 and abs(spreads[0] - 0.5) < 0.05
    assert (
        means[2] < means[1] < means[0] - 0.2
        and spreads[2] < spreads[1] < spreads[0] - 0.1
    )


def test_what_is_passed_in_stays_as_it_was():
    ids, x = np.array([1, 2, 1]), np.ones((3, 2))
    drop_condition(ids, 1.0, 0, np.random.default_rng(4))
    guided(Model(), ids, 0, 2)(x, 1)
    assert ids.tolist() == [1, 2, 1] and (x == 1).all()
