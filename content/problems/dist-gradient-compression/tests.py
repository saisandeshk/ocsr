import numpy as np

from _load import load_solution

mod = load_solution(__file__)
Sender, mean_of = mod.Sender, mod.mean_of


def test_the_largest_entries_are_sent():
    places, values = Sender(5, 2).send(np.array([0.1, -3.0, 0.2, 2.0, 1.0]))
    assert places.tolist() == [1, 3] and values.tolist() == [-3, 2]


def test_what_was_not_sent_is_added_to_the_next():
    s = Sender(3, 1)
    assert s.rest.tolist() == [0, 0, 0]
    s.send(np.array([4.0, 3.0, 1.0]))
    assert s.rest.tolist() == [0, 3, 1]
    places, values = s.send(np.array([4.0, 3.0, 1.0]))
    assert (
        places.tolist() == [1]
        and values.tolist() == [6]
        and s.rest.tolist() == [4, 0, 2]
    )


def test_equal_entries_go_from_the_front():
    places, _ = Sender(4, 2).send(np.array([1.0, -2.0, 2.0, 2.0]))
    assert places.tolist() == [1, 2]


def test_everything_arrives_or_waits():
    rng = np.random.default_rng(0)
    s, total, arrived = Sender(50, 3), np.zeros(50), np.zeros(50)
    for _ in range(40):
        g = rng.normal(size=50)
        total += g
        places, values = s.send(g)
        assert len(places) == 3 and (np.diff(places) > 0).all()
        arrived[places] += values
        np.testing.assert_allclose(arrived + s.rest, total, atol=1e-9)


def test_a_small_steady_entry_gets_its_turn():
    s = Sender(2, 1)
    sent = [s.send(np.array([5.0, 1.0]))[0][0] for _ in range(12)]
    assert sent.count(1) == 2 and sent[:5] == [0] * 5


def test_two_cards_are_added_place_by_place():
    messages = [
        (np.array([0, 2]), np.array([4.0, 6.0])),
        (np.array([2, 3]), np.array([2.0, -7.0])),
    ]
    assert mean_of(messages, 5).tolist() == [2, 0, 4, -3.5, 0]


def test_the_gradient_that_is_passed_in_stays():
    s, g = Sender(3, 1), np.array([1.0, 2.0, 3.0])
    s.send(g)
    s.send(g)
    assert g.tolist() == [1, 2, 3]


def test_a_sent_value_does_not_change_afterwards():
    s = Sender(3, 2)
    _, values = s.send(np.array([1.0, 5.0, 4.0]))
    s.send(np.array([9.0, 9.0, 9.0]))
    assert values.tolist() == [5, 4]
