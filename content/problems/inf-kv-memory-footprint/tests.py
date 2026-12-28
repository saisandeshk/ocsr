import pytest
from solution import bytes_per_token, cheapest, cost

CARD = {"name": "card", "price": 1.0, "bandwidth": float("inf")}
RAM = {"name": "ram", "price": 0.1, "bandwidth": 1000.0}
AGAIN = {"name": "again"}


def test_keys_and_values_both_count():
    assert (
        bytes_per_token(layers=3, kv_heads=2, head_dim=5, itemsize=2)
        == 2 * 3 * 2 * 5 * 2
    )
    assert type(bytes_per_token(32, 8, 128, 2)) is int


def test_computing_again_does_not_depend_on_the_pause():
    for pause in (0, 10, 1e6):
        assert cost(
            AGAIN, tokens=500, pause=pause, size=4, memory=1e4, speed=100
        ) == pytest.approx(5.0)


def test_a_fifth_of_the_card_for_ten_seconds():
    assert cost(
        CARD, tokens=500, pause=10, size=4, memory=1e4, speed=100
    ) == pytest.approx(2.0)


def test_another_memory_costs_its_rent_and_the_way_back():
    # 2000 bytes: a tenth of the price for 10 seconds, and 2 seconds of copying
    assert cost(
        RAM, tokens=500, pause=10, size=4, memory=1e4, speed=100
    ) == pytest.approx(0.2 + 2.0)


def test_the_best_way_changes_with_the_pause():
    ways = [CARD, RAM, AGAIN]
    best = [
        cheapest(ways, 500, pause, 4, 1e4, 100) for pause in (1, 9, 20, 149, 151, 9999)
    ]
    assert best == ["card", "card", "ram", "ram", "again", "again"]


def test_the_length_of_the_conversation_does_not_matter():
    ways = [CARD, RAM, AGAIN]
    for pause in (5, 50, 500):
        assert (
            len(
                {
                    cheapest(ways, tokens, pause, 4, 1e4, 100)
                    for tokens in (1, 100, 10**6)
                }
            )
            == 1
        )


def test_equal_costs_go_to_the_first_way():
    # On the card, 25 seconds cost the same as computing again:
    # M / (b v) = 1e4 / (4 * 100)
    assert cheapest([AGAIN, CARD], 100, 25, 4, 1e4, 100) == "again"
    assert cheapest([CARD, AGAIN], 100, 25, 4, 1e4, 100) == "card"
