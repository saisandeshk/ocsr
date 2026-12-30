import numpy as np

from _load import load_solution

_module = load_solution(__file__)
scale_loss, has_inf_or_nan = _module.scale_loss, _module.has_inf_or_nan
unscale_gradients, next_scale = _module.unscale_gradients, _module.next_scale


def test_the_loss_and_back():
    assert scale_loss(0.5, 1024.0) == 512
    got = unscale_gradients([np.array([1024.0, 2048.0]), np.array([[512.0]])], 1024.0)
    assert np.allclose(got[0], [1, 2]) and np.allclose(got[1], [[0.5]])


def test_small_gradients_survive_the_way_through_float16():
    exact = np.array([3e-9, -2e-8, 1e-5])
    assert np.array_equal(exact.astype(np.float16)[:2], [0, 0])
    got = unscale_gradients([(exact * 65536).astype(np.float16)], 65536.0)[0]
    assert np.allclose(got, exact, rtol=1e-3, atol=0)


def test_the_result_has_32_bits_or_more():
    for given, want in (
        (np.float16, np.float32),
        (np.float32, np.float32),
        (np.float64, np.float64),
    ):
        assert unscale_gradients([np.ones(2, given)], 2.0)[0].dtype == want


def test_one_bad_number_anywhere_is_found():
    good = np.ones((2, 3))
    assert has_inf_or_nan([good, good]) is False
    assert has_inf_or_nan([]) is False
    for bad in (np.inf, -np.inf, np.nan):
        spoiled = good.copy()
        spoiled[1, 2] = bad
        assert has_inf_or_nan([good, spoiled]) is True
        assert has_inf_or_nan([spoiled, good]) is True


def test_large_numbers_are_not_infinite():
    assert has_inf_or_nan([np.array([1e300, -1e300])]) is False


def test_an_overflow_halves_the_scale():
    assert next_scale(1024.0, 1999, True) == (512, 0)
    assert next_scale(1024.0, 0, True) == (512, 0)
    assert next_scale(1.0, 5, True) == (0.5, 0)


def test_good_steps_are_counted_until_the_scale_doubles():
    assert next_scale(1024.0, 0, False) == (1024, 1)
    assert next_scale(1024.0, 1998, False) == (1024, 1999)
    assert next_scale(1024.0, 1999, False) == (2048, 0)
    # With an interval of 3, the third good step doubles.
    scale, good = 8.0, 0
    seen = []
    for _ in range(7):
        scale, good = next_scale(scale, good, False, growth_interval=3)
        seen.append(scale)
    assert seen == [8, 8, 16, 16, 16, 32, 32]


def test_a_training_run_finds_the_largest_scale_that_works():
    # The largest gradient is 0.5, and float16 ends at 65504.
    # So 2 ** 16 is fine and 2 ** 17 is too much.
    exact, scale, good, lost = np.array([0.5, 1e-6]), 2.0**20, 0, 0
    for _ in range(40):
        with np.errstate(over="ignore"):
            gradients = [(exact * scale).astype(np.float16)]
        overflowed = has_inf_or_nan(gradients)
        lost += overflowed
        if not overflowed:
            assert np.allclose(unscale_gradients(gradients, scale)[0], exact, rtol=1e-2)
        scale, good = next_scale(scale, good, overflowed, growth_interval=10)
    # Four steps down from 2 ** 20 to 2 ** 16, then one in eleven is lost.
    assert scale == 2.0**16 and lost == 7


def test_the_gradients_stay_as_they_were():
    gradients = [np.array([100.0]), np.array([4.0])]
    unscale_gradients(gradients, 2.0)
    assert gradients[0][0] == 100 and gradients[1][0] == 4 and len(gradients) == 2
