---
name: dist-clock-offset
title: What time is it over there? (NTP, and clocks that lie)
tags: [distributed-systems, networking, sorting]
difficulty: Intermediate
---

## Statement

The clock of a computer is wrong by some seconds a week. So it asks another one for the time. But the answer has been on its way for a while, and nobody knows for how long. When it arrives, it is out of date. The trick is to note four times, two on each side. From these, one can compute how far the own clock is off, *and by how much this result can be wrong at most*. This is how nearly every computer in the world sets its clock, with the Network Time Protocol.

There is a second problem. The clock over there may be wrong as well. So one asks several, and looks for the time on which most of them agree.

Write three functions.

- `offset(sent, received, answered, arrived)` gets four times. `sent` and `arrived` are read from the own clock: when the question left and when the answer came. `received` and `answered` are read from the other clock. It returns a pair: the *offset* that has to be added to the own clock so that it agrees with the other one, computed as if both ways took the same time, and the *error* that this can have at most.
- `best(samples)` gets a list of such quadruples from the same server and returns the pair with the smallest error.
- `agree(answers)` gets a list of pairs `(offset, error)` from different servers. Each one says that the true offset is between `offset - error` and `offset + error`, both included. Return the triple `(low, high, count)`: the interval that lies within the largest possible number of these ranges, and this number.

### Example

The own clock is 5 seconds late. The way there takes 10 milliseconds and the way back 30. Then four servers are asked, and one of them lies.

```python
question = 100.000, 105.010, 105.012, 100.042
shift, error = offset(*question)
print(round(shift, 3), round(error, 3))

answers = [(5.01, 0.02), (4.99, 0.03), (5.03, 0.04), (7.5, 0.001)]
low, high, count = agree(answers)
print(round(low, 3), round(high, 3), count)
```

```text output
4.99 0.02
4.99 5.02 3
```

The computed offset is wrong by 10 milliseconds, less than the limit of 20. And the clock with the smallest error of all is the one that is wrong by seconds.

### Rules

- A message takes at least no time at all. Nothing else is known about the two ways. The clocks run at the same speed while question and answer are on their way.
- `best` and `agree` get at least one entry.
- If several intervals lie in equally many ranges, `agree` returns the first one, the one with the smallest `low`. The interval is as wide as possible, and may be a single point.
- Two ranges that touch in one point have this point in common.
- The number of answers can be large. So `agree` takes $O(n \log n)$.

### Hints

<details>
<summary>Hint 1: two equations</summary>

Let $\theta$ be the true offset, $a$ the time for the way there and $b$ for the way back. Write down what the other clock shows on arrival, and what the own one shows at the end. What do you get for $\theta$ if $a = b$? And how far off is that otherwise?

</details>

<details>
<summary>Hint 2: ranges as events</summary>

Walk along the line from left to right. At the beginning of a range, the number of ranges goes up by one, at an end it goes down. What has to come first if a beginning and an end fall on the same point?

</details>

## Theory

### Why half of the round trip is the limit

Let the times be $t_0, t_1, t_2, t_3$ in the order of the arguments, $\theta$ the true offset, and $a$ and $b$ the times for the two ways. Then

$$
t_1 = t_0 + a + \theta, \qquad t_3 = t_2 + b - \theta
$$

If one subtracts the second from the first and takes half of it, one gets

$$
\underbrace{\frac{(t_1 - t_0) + (t_2 - t_3)}{2}}_{\text{computed}} = \theta + \frac{a - b}{2}
$$

The sum of the two gives $a + b = (t_3 - t_0) - (t_2 - t_1)$, the time on the way in both directions. It is known exactly. Since neither $a$ nor $b$ is negative, $|a - b| \le a + b$. So the computed offset is wrong by at most $\frac{a + b}{2}$.

No cleverness makes this better. With a question and an answer, one can never tell a clock that is off from a way that is longer in one direction.

## Explanation

The error becomes smaller only if the round trip becomes shorter. That is why one asks a server nearby, asks several times, and keeps the quickest answer: a message that has never waited in a queue tells the most. Within a data center, one comes below a millisecond in this way. For better values, the network card itself has to note the times.

Finding the interval on which most agree goes back to Keith Marzullo, 1984. The *majority* is important here, and not the claimed precision. The mean of the four answers in the example would be wrong by more than half a second. To expose one liar, one needs three clocks. With two that contradict each other, nobody knows who is right.

There is one thing that one should not do with the result: set the clock back. A program that measures a duration would get a negative number. Therefore the clock is made to run a little slower for a while, until it is right again. And for durations one uses a clock that only ever goes forward, in Python `time.monotonic()`.

Google's Spanner does not throw the error away. Its clock answers with an interval, and [a transaction waits until the interval has passed](dtx-commit-wait).

## Afterwards

<details>
<summary>How does a computer find out how far its clock is off, though the answer needs time?</summary>

It notes when the question left and when the answer came, and the other side does the same. If both ways take the same time, the transport times cancel out.

</details>

<details>
<summary>How large can the error of this method be?</summary>

At most half of the time that the messages were on their way in both directions. This happens if one of the two ways took no time at all.

</details>

<details>
<summary>How many clocks does one need to find one that is wrong?</summary>

Three. Two agree, and the third one is outvoted. With two clocks one only sees that something is wrong.

</details>
