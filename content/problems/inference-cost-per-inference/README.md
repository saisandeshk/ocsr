---
name: inference-cost-per-inference
title: How many servers do you reserve?
tags: [cost, optimization]
difficulty: Intermediate
---

## Statement

A cloud rents out a GPU server for 4 dollars per hour, to whoever comes. If you promise to pay for a whole year, day and night, it costs 1.80 per hour. Your service needs 2 servers at night and 20 at noon. If you reserve 20, most of them stand idle at night, and you pay for them. If you reserve none, you pay the high price for the two that run all the time. The best number lies in between.

`demand[t]` says how many servers are needed in hour $t$. With $r$ reserved ones, that hour costs

$$r \cdot \text{reserved} + \max(\text{demand}_t - r,\ 0) \cdot \text{on\_demand}$$

Write

- `bill(demand, r, reserved, on_demand)`: the cost of all hours together.
- `best_reservation(demand, reserved, on_demand)`: the number $r$ with the smallest bill, and the smallest of several. $r$ is a whole number from 0 on.

### Example

A day with a night, a morning and a noon. The 20 servers of noon are needed in 4 of 24 hours, and that is too seldom.

```python
demand = np.array([2] * 8 + [8] * 6 + [20] * 4 + [8] * 6)
for r in (0, 2, 8, 20):
    print(r, bill(demand, r, 1.8, 4.0))
print(best_reservation(demand, 1.8, 4.0))
```

```text output
0 768.0
2 662.4
8 537.6
20 864.0
8
```

### Rules

- `demand` is an array of whole numbers, at least one. `reserved` can be higher than `on_demand`; then nothing is reserved.
- `best_reservation` has to work for a year of hours and for demands up to a million without trying every $r$ against every hour.

### Hints

<details>
<summary>Hint 1: is one more worth it?</summary>

Suppose that you have reserved $r$ servers and think about one more. It costs `reserved` in *every* hour. In which hours does it save something, and how much?

</details>

<details>
<summary>Hint 2: a share of the hours</summary>

One more pays if the demand is above $r$ in more than a certain share of all hours. So the answer has to do with a quantile of the demand.

</details>

## Theory

### The rule of the last server

Server number $r + 1$ costs `reserved` per hour, all the time. It saves `on_demand` in every hour in which the demand is above $r$. Let $N$ be the number of hours and $N_r$ the number of hours with a demand above $r$. It pays if

$$N_r \cdot \text{on\_demand} > N \cdot \text{reserved} \quad\Longleftrightarrow\quad \frac{N_r}{N} > \frac{\text{reserved}}{\text{on\_demand}}$$

With 1.80 and 4 dollars, that is: reserve every server that is needed in more than 45 % of all hours. $N_r$ falls with $r$, so the first $r$ for which it is no longer true is the best one. Nobody has to know how high the peak is, only how *often* each level is reached.

The same rule tells a baker how many loaves to bake for tomorrow, if a missing one costs more than one that is left over. It is known as the newsvendor problem.

### From the bill to the price of an answer

Divide the bill by the number of requests that were served in these hours. This is the honest price per request. The price that one gets from "4 dollars per hour, 50 requests per second" assumes that the server is busy every second. At a mean use of 30 %, a request costs more than three times as much.

## Explanation

Sorted from the largest to the smallest demand, position $k = \lfloor N \cdot \text{reserved}/\text{on\_demand} \rfloor$ holds the answer: exactly the demand that is exceeded in at most $k$ hours. That is one sorting, whatever the size of the numbers is.

Rounding can spoil the border case where the last server brings neither gain nor loss. The solution therefore compares $N_r \cdot \text{on\_demand}$ with $N \cdot \text{reserved}$ for the candidates, and not two quotients.

A third kind of server costs perhaps a dollar and can be taken away at any moment. It is right for work that can wait or start again, such as large batch jobs, and wrong for visitors who are waiting.

## Afterwards

<details>
<summary>When does it pay to reserve one more server?</summary>

When it is needed in a larger share of all hours than the reserved price is of the price on demand. With half the price, that is more than half of the hours.

</details>

<details>
<summary>Why is a request more expensive than "price per hour by requests per hour at full load"?</summary>

The server is not busy all the time, and the idle hours have to be paid as well. The real price is the bill divided by the requests that were served.

</details>
