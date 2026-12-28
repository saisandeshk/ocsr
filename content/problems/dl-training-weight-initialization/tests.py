import numpy as np

from _load import load_solution

_module = load_solution(__file__)
xavier_normal_std, xavier_uniform_bound = (
    _module.xavier_normal_std,
    _module.xavier_uniform_bound,
)
kaiming_normal_std, kaiming_uniform_bound = (
    _module.kaiming_normal_std,
    _module.kaiming_uniform_bound,
)


def test_xavier_by_hand():
    # 2 / (3 + 5) = 1/4, whose root is 1/2.
    # For the uniform draw a^2 / 3 = 2 / (2 + 4), so a = 1.
    assert np.isclose(xavier_normal_std(3, 5), 0.5)
    assert np.isclose(xavier_uniform_bound(2, 4), 1)


def test_kaiming_by_hand():
    # 2 / 8 = 1/4, whose root is 1/2. For the uniform draw a^2 / 3 = 2 / 6, so a = 1.
    assert np.isclose(kaiming_normal_std(8), 0.5)
    assert np.isclose(kaiming_uniform_bound(6), 1)


def test_the_gain_is_squared_only_in_the_variance():
    # 3^2 / 9 = 1 for the normal draw, and a^2 / 3 = 4^2 / 3 for the uniform one.
    assert np.isclose(kaiming_normal_std(9, gain=3.0), 1)
    assert np.isclose(kaiming_uniform_bound(3, gain=4.0), 4)


def test_xavier_treats_both_lengths_alike():
    assert np.isclose(xavier_normal_std(10, 90), xavier_normal_std(90, 10))
    assert np.isclose(xavier_uniform_bound(10, 90), xavier_uniform_bound(90, 10))


def test_draws_have_the_variance_of_the_table():
    # With 200,000 draws, the measured variance is off by less than one percent.
    rng = np.random.default_rng(0)
    a, b = xavier_uniform_bound(30, 70), kaiming_uniform_bound(50)
    assert np.isclose(rng.uniform(-a, a, 200_000).var(), 2 / 100, rtol=0.01)
    assert np.isclose(rng.uniform(-b, b, 200_000).var(), 2 / 50, rtol=0.01)


def test_twenty_layers_with_relu_keep_the_size():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(50, 200))
    before = (x**2).mean()
    for fan_out in [300, 200] * 10:
        a = kaiming_uniform_bound(x.shape[1])
        y = x @ rng.uniform(-a, a, (x.shape[1], fan_out))
        x = np.maximum(y, 0)
    assert (
        1 / 3 < (y**2).mean() / before / 2 < 3
    )  # 2: no ReLU has halved the first input


def test_the_results_are_single_numbers():
    for got in (
        xavier_normal_std(3, 5),
        xavier_uniform_bound(3, 5),
        kaiming_normal_std(3),
        kaiming_uniform_bound(3),
    ):
        assert np.ndim(got) == 0
