import random
import time

from _load import load_solution

OrderBook = load_solution(__file__).OrderBook


def filled(*orders):
    book = OrderBook()
    for order in orders:
        book.add(*order)
    return book


def test_an_order_without_a_partner_waits():
    book = OrderBook()
    assert book.best() == (None, None)
    assert book.add("buy", 10, 5) == (1, []) and book.best() == (10, None)
    assert book.add("sell", 11, 5) == (2, []) and book.best() == (10, 11)


def test_the_price_of_the_waiting_order_counts():
    assert filled(("sell", 100, 5)).add("buy", 105, 5) == (2, [(100, 5, 1)])
    assert filled(("buy", 100, 5)).add("sell", 95, 5) == (2, [(100, 5, 1)])


def test_the_best_price_comes_first():
    assert filled(("sell", 12, 1), ("sell", 10, 1), ("sell", 11, 1)).add("buy", 12, 3)[
        1
    ] == [(10, 1, 2), (11, 1, 3), (12, 1, 1)]
    assert filled(("buy", 10, 1), ("buy", 12, 1), ("buy", 11, 1)).add("sell", 11, 3)[
        1
    ] == [(12, 1, 2), (11, 1, 3)]


def test_at_the_same_price_the_older_one_comes_first():
    assert filled(("sell", 9, 2), ("sell", 9, 2), ("sell", 9, 2)).add("buy", 9, 5)[
        1
    ] == [(9, 2, 1), (9, 2, 2), (9, 1, 3)]
    assert filled(("buy", 9, 2), ("buy", 9, 2)).add("sell", 9, 3)[1] == [
        (9, 2, 1),
        (9, 1, 2),
    ]


def test_the_rest_of_a_newcomer_waits():
    book = filled(("sell", 10, 3))
    assert book.add("buy", 10, 8) == (2, [(10, 3, 1)]) and book.best() == (10, None)
    assert book.add("sell", 10, 9) == (3, [(10, 5, 2)]) and book.best() == (None, 10)


def test_a_part_that_is_left_keeps_its_place():
    book = filled(("sell", 7, 10), ("sell", 7, 10))
    book.add("buy", 7, 4)
    assert book.add("buy", 7, 8)[1] == [(7, 6, 1), (7, 2, 2)]


def test_a_canceled_order_is_gone():
    book = filled(("buy", 8, 1), ("buy", 9, 1), ("buy", 7, 1))
    assert book.cancel(2) and book.best() == (8, None) and not book.cancel(2)
    assert book.add("sell", 1, 5) == (4, [(8, 1, 1), (7, 1, 3)])


def test_filled_and_unknown_orders_cannot_be_canceled():
    book = filled(("buy", 8, 1), ("sell", 8, 1))
    assert (
        not book.cancel(1)
        and not book.cancel(2)
        and not book.cancel(77)
        and book.best() == (None, None)
    )


def test_it_does_what_a_slow_book_does():
    rng = random.Random(4)
    book, waiting, n = OrderBook(), [], 0
    for _ in range(3000):
        if waiting and rng.random() < 0.25:
            gone = rng.choice(waiting)
            waiting.remove(gone)
            assert book.cancel(gone[1])
            continue
        n += 1
        side, price, amount = (
            rng.choice(["buy", "sell"]),
            rng.randint(90, 110),
            rng.randint(1, 9),
        )
        trades = []
        fits = [
            w
            for w in waiting
            if w[2] != side and (w[0] <= price if side == "buy" else w[0] >= price)
        ]
        for w in sorted(fits, key=lambda w: (w[0] if side == "buy" else -w[0], w[1])):
            if amount:
                taken = min(amount, w[3])
                trades.append((w[0], taken, w[1]))
                amount, w[3] = amount - taken, w[3] - taken
        waiting = [w for w in waiting if w[3]] + (
            [[price, n, side, amount]] if amount else []
        )
        assert book.add(side, price, sum(t[1] for t in trades) + amount) == (n, trades)
        bids, offers = ([w[0] for w in waiting if w[2] == s] for s in ("buy", "sell"))
        assert book.best() == (max(bids, default=None), min(offers, default=None))


def test_many_orders_are_quick():
    rng = random.Random(5)
    book = OrderBook()
    start = time.thread_time()
    for i in range(60_000):
        book.add("buy", rng.randint(1, 1000), 1)
        if i % 2:
            book.cancel(rng.randint(1, i))
        book.best()
    assert time.thread_time() - start < 1.5
