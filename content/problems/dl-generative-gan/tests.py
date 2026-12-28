import math
import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
judge_loss, forger_loss = mod.judge_loss, mod.forger_loss


def slope(f, x, h=1e-6):
    out = np.zeros_like(x)
    for i in range(len(x)):
        step = np.zeros_like(x)
        step[i] = h
        out[i] = (f(x + step) - f(x - step)) / (2 * h)
    return out


def test_who_can_only_guess_has_two_ln_two():
    loss, _, _ = judge_loss(np.zeros(3), np.zeros(5))
    assert type(loss) is float and math.isclose(loss, 2 * math.log(2))


def test_the_judge_by_hand():
    # Probabilities 3/4 and 1/4 for the real ones, 1/4 for the forged one.
    a = math.log(3)
    loss, on_real, on_fake = judge_loss(np.array([a, -a]), np.array([-a]))
    assert math.isclose(
        loss, -(math.log(3 / 4) + math.log(1 / 4)) / 2 - math.log(3 / 4)
    )
    assert np.allclose(on_real, [-1 / 8, -3 / 8]) and np.allclose(on_fake, [1 / 4])


def test_the_forger_by_hand():
    a = math.log(3)
    loss, on_fake = forger_loss(np.array([a, -a]))
    assert math.isclose(loss, -(math.log(3 / 4) + math.log(1 / 4)) / 2) and np.allclose(
        on_fake, [-1 / 8, -3 / 8]
    )
    loss, on_fake = forger_loss(np.array([a, -a]), sure=True)
    assert math.isclose(loss, (math.log(1 / 4) + math.log(3 / 4)) / 2) and np.allclose(
        on_fake, [-3 / 8, -1 / 8]
    )


def test_the_slopes_are_those_of_the_losses():
    rng = np.random.default_rng(0)
    real, fake = rng.normal(size=4) * 2, rng.normal(size=7) * 2
    _, on_real, on_fake = judge_loss(real, fake)
    assert np.allclose(
        on_real, slope(lambda s: judge_loss(s, fake)[0], real), atol=1e-8
    )
    assert np.allclose(
        on_fake, slope(lambda s: judge_loss(real, s)[0], fake), atol=1e-8
    )
    for sure in (False, True):
        assert np.allclose(
            forger_loss(fake, sure)[1],
            slope(lambda s: forger_loss(s, sure)[0], fake),
            atol=1e-8,
        )


def test_a_bad_forgery_teaches_only_with_the_second_wish():
    fake = np.array([-9.0])
    assert (
        abs(forger_loss(fake, sure=True)[1][0]) < 0.001
        and forger_loss(fake)[1][0] < -0.999
    )


def test_both_wishes_point_the_same_way():
    fake = np.linspace(-8, 8, 17)
    assert (forger_loss(fake)[1] < 0).all() and (
        forger_loss(fake, sure=True)[1] < 0
    ).all()


def test_scores_in_the_thousands_stay_finite():
    far = np.array([-3000.0, 3000.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        loss, on_real, on_fake = judge_loss(far, far)
        hope, sure = forger_loss(far), forger_loss(far, sure=True)
    assert (
        math.isclose(loss, 3000)
        and np.allclose(on_real, [-0.5, 0])
        and np.allclose(on_fake, [0, 0.5])
    )
    assert math.isclose(hope[0], 1500) and np.allclose(hope[1], [-0.5, 0])
    assert math.isclose(sure[0], -1500) and np.allclose(sure[1], [0, -0.5])


def test_the_scores_stay_as_they_were():
    real, fake = np.array([1.0, 2.0]), np.array([3.0])
    judge_loss(real, fake)
    forger_loss(fake)
    assert real.tolist() == [1.0, 2.0] and fake.tolist() == [3.0]
