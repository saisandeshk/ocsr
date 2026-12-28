import pytest
from _load import load_solution

learning_rate = load_solution(__file__).learning_rate


def test_the_target_grows_with_the_batch():
    assert [learning_rate(10, b) for b in (256, 512, 8192)] == pytest.approx(
        [0.1, 0.2, 3.2]
    )


def test_the_warmup_begins_with_the_rate_of_the_small_batch():
    assert learning_rate(0, 8192) == pytest.approx(0.1)
    assert learning_rate(0, 1024, base=0.4, reference=512) == pytest.approx(0.4)


def test_the_warmup_is_a_straight_line():
    assert learning_rate(1, 8192) == pytest.approx(0.1 + 3.1 / 5)
    assert learning_rate(2.5, 8192) == pytest.approx((0.1 + 3.2) / 2)


def test_each_step_of_the_warmup_adds_the_same():
    # 1.28 million images in batches of 8192 are 156.25 steps in an epoch.
    rates = [learning_rate(step / 156.25, 8192) for step in range(782)]
    gains = [b - a for a, b in zip(rates, rates[1:])]
    assert gains == pytest.approx([3.1 / 781.25] * 781)


def test_the_rate_does_not_jump_where_the_warmup_ends():
    assert learning_rate(5 - 1e-9, 4096) == pytest.approx(learning_rate(5, 4096))


def test_it_drops_exactly_at_the_given_epochs():
    rates = [learning_rate(e, 2560) for e in (29.99, 30, 59.99, 60, 79.99, 80, 90)]
    assert rates == pytest.approx([1.0, 0.1, 0.1, 0.01, 0.01, 0.001, 0.001])


def test_a_schedule_of_your_own():
    got = [
        learning_rate(e, 300, base=1.0, reference=100, warmup=2, drops=(4,))
        for e in (0, 1, 2, 3, 4, 9)
    ]
    assert got == pytest.approx([1.0, 2.0, 3.0, 3.0, 0.3, 0.3])


def test_without_a_warmup_the_target_applies_at_once():
    assert learning_rate(0, 1024, warmup=0) == pytest.approx(0.4)


def test_the_small_batch_keeps_its_rate():
    assert [learning_rate(e, 256) for e in (0, 1, 4, 5, 20)] == pytest.approx([0.1] * 5)
