import math
import random

from _load import load_solution

mod = load_solution(__file__)
cool, cooling_rate, minutes_until = mod.cool, mod.cooling_rate, mod.minutes_until
milk = mod.milk


def close(x, y, rel=1e-9):
    return math.isclose(x, y, rel_tol=rel)


def in_small_steps(start, room, rate, minutes, n=2000):
    """Follows the law itself: in each step the slope at the middle of the step."""
    h, temperature = minutes / n, start
    for _ in range(n):
        middle = temperature - h / 2 * rate * (temperature - room)
        temperature -= h * rate * (middle - room)
    return temperature


def test_the_distance_falls_by_equal_factors():
    # From 90 to 60 in ten minutes: 70, 40, and then 40 * 4 / 7 degrees above the room.
    k = cooling_rate(90, 60, 20, 10)
    assert close(cool(90, 20, k, 10), 60)
    assert close(cool(90, 20, k, 20), 20 + 160 / 7)
    assert close(cool(90, 20, k, 0), 90)


def test_the_law_followed_in_small_steps():
    rng = random.Random(0)
    for _ in range(20):
        start, room = rng.uniform(-10, 100), rng.uniform(0, 30)
        k, t = rng.uniform(0.01, 0.2), rng.uniform(1, 20)
        assert close(
            cool(start, room, k, t), in_small_steps(start, room, k, t), rel=1e-5
        )


def test_the_rate_from_two_temperatures():
    assert close(cooling_rate(100, 60, 20, 5), math.log(2) / 5)
    assert close(cooling_rate(36, 21, 20, 8), math.log(2) / 2)


def test_something_cold_gets_warmer():
    k = cooling_rate(4, 12, 20, 30)
    assert close(k, math.log(2) / 30) and close(cool(4, 20, k, 60), 16)
    assert close(minutes_until(4, 18, 20, k), 90)


def test_the_time_and_the_temperature_agree():
    rng = random.Random(1)
    for _ in range(50):
        room, k = rng.uniform(-5, 25), rng.uniform(0.01, 1)
        start = room + rng.uniform(20, 70)
        goal = room + rng.uniform(1, 19)
        t = minutes_until(start, goal, room, k)
        assert t > 0 and close(cool(start, room, k, t), goal)
        assert close(minutes_until(goal, start, room, k), -t)


def test_cold_milk_belongs_into_the_cup_at_once():
    rng = random.Random(2)
    for _ in range(50):
        room, share = rng.uniform(15, 30), rng.uniform(0.05, 0.5)
        k, t = rng.uniform(0.01, 0.2), rng.uniform(1, 30)
        now, later = milk(90, 5, share, room, k, t)
        assert now > later
        # The gain is what the room gives to milk that is cooled no longer.
        warmed = cool(5, room, k, t) - 5
        assert close(now - later, share * warmed, rel=1e-6)


def test_milk_at_room_temperature_makes_no_difference():
    now, later = milk(80, 21, 0.3, 21, 0.05, 12)
    assert close(now, later)
    now, later = milk(80, 60, 0.3, 21, 0.05, 12)
    assert now < later


def test_no_waiting_and_no_milk():
    assert all(close(x, 0.8 * 90 + 0.2 * 5) for x in milk(90, 5, 0.2, 20, 0.1, 0))
    assert all(close(x, cool(90, 20, 0.1, 7)) for x in milk(90, 5, 0, 20, 0.1, 7))
