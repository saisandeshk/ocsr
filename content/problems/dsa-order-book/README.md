---
name: dsa-order-book
title: Best price first, and at the same price whoever came first (order book)
tags: [data-structures, heap, design]
difficulty: Advanced
---

## Statement

At a stock exchange, no person decides who buys from whom. Buyers say how much they want and what they pay at most, sellers what they want at least. Whatever fits is traded at once. The rest waits in the *order book* until somebody comes to whom it fits.

Two rules decide whose turn it is. The best price comes first: for a buyer the lowest offer, for a seller the highest bid. At the same price, the order that has waited longer comes first.

Write a class `OrderBook`:

- `add(side, price, amount)` takes an order, with `side` as `"buy"` or `"sell"`. It is matched against the waiting orders of the other side as long as something is left of it and the best of them fits: a buyer takes offers at their price or below, a seller bids at their price or above. A trade happens at the price of the order that was *waiting*, over as much as both have. What is left waits. The method returns the pair of the number of the new order and a list of its trades: `(price, amount, number of the waiting order)`, in the order in which they happened. The orders are numbered 1, 2, 3 and so on.
- `cancel(number)` takes a waiting order out. It returns whether the order was still waiting.
- `best()` returns the pair of the highest bid and the lowest offer that are waiting, with `None` for an empty side.

### Example

```python
book = OrderBook()
for side, price, amount in [("sell", 102, 5), ("sell", 101, 3), ("sell", 101, 4),
                            ("buy", 99, 10)]:
    book.add(side, price, amount)
print(book.best())
print(book.add("buy", 102, 9))
print(book.best())
print(book.cancel(4), book.cancel(4), book.best())
print(book.add("sell", 90, 1))
```

```text output
(99, 101)
(5, [(101, 3, 2), (101, 4, 3), (102, 2, 1)])
(99, 102)
True False (None, 102)
(6, [])
```

### Rules

- Prices and amounts are whole numbers above 0.
- An order that was filled in part keeps its place in the line with the rest of its amount.
- `cancel` returns `False` for a number that does not exist, was filled or was cancelled before.
- With $n$ waiting orders, `add` should need about $\log n$ steps for each trade and for the order itself, `cancel` hardly any, and `best` hardly any on average.

### Hints

<details>
<summary>Hint 1: two heaps</summary>

`heapq` always gives the smallest entry. With entries `(price, number)` for the offers, this is the lowest price and, at equal prices, the oldest order. What has to be stored for the bids, so that the *highest* price comes first?

</details>

<details>
<summary>Hint 2: how to take something out of the middle of a heap</summary>

One does not. Keep a dictionary from the number of an order to what is left of it, and remove it only there. An entry of the heap whose number is not in the dictionary any more is thrown away when it comes to the top.

</details>

## Theory

### Lazy deletion

A heap knows its smallest entry, and nothing about where all the others are. To find one in the middle takes as long as in a list. So one leaves the dead entries where they are. Each of them is thrown away once, when it comes to the top, and that costs $\log n$. Spread over all calls, nothing is lost.

The same trick is in [Dijkstra's algorithm](sheet-dijkstra-shortest-paths) with a heap: a shorter way to a place puts in a new entry, and the old one is ignored later.

### Why the waiting price?

Whoever waits has said publicly: "I sell at 101." The one who comes and would pay 102 finds this offer and takes it. So a trade is never worse for the newcomer than what they have asked for. The difference is their gain, for having come at the right moment.

## Explanation

In the example, the order for 9 pieces at 102 takes the two offers at 101 first, the older one before the younger, and then 2 of the 5 pieces at 102. The rest of 3 keeps its place.

Real exchanges keep one queue for each price, and a sorted structure of the prices. Then an order can be taken out of its queue directly, and one can say how much is offered at each price, which people want to see. With the two heaps this second question would be slow.

The order in which things happen is all that counts here. So such a system works through its orders in one single thread, one after the other, and gets its speed from memory that lies close together. Several threads would have to agree on who came first.

## Afterwards

<details>
<summary>How can one remove an entry from the middle of a heap?</summary>

By marking it as gone in a dictionary, and throwing it away when it comes to the top. Each entry is removed once, so the cost is spread.

</details>

<details>
<summary>In which order are waiting orders served at an exchange?</summary>

The best price first, and at equal prices the one that has waited longest. The trade happens at the price of the waiting order.

</details>
