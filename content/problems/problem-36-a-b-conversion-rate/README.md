---
name: problem-36-a-b-conversion-rate
title: The same visitor, the same button
tags: [experiments, hashing]
difficulty: Beginner
---

## Statement

A shop tests a new button. Half of the visitors should see it, and each visitor should see the same one on every visit. Flipping a coin on each visit breaks this. Storing who got what works, but needs a table that every server can reach. The usual answer is a *hash*: from the visitor's name, a function computes a number between 0 and 1 that looks random and is always the same.

An experiment begins with a small share of the traffic, say 10 %, and is turned up to 50 % when nothing has gone wrong. Nobody may change sides on that day. Write `arm(visitor, experiment, traffic)`, which returns

- `None` if the visitor is not part of the experiment. A share of `traffic` (a number from 0 to 1) of all visitors is part of it.
- `"control"` or `"treatment"` otherwise, each for half of those who are in it.

The starter brings `bucket(text)`, which turns any text into a number in $[0, 1)$.

### Example

Of 10,000 visitors, about 1,000 are in the experiment at first, and all of them stay on their side when the traffic goes up.

```python
visitors = [f"visitor-{i}" for i in range(10_000)]
before = {v: arm(v, "button", 0.1) for v in visitors}
after = {v: arm(v, "button", 0.5) for v in visitors}
print([list(before.values()).count(a) for a in ("control", "treatment", None)])
inside = [v for v in visitors if before[v] is not None]
print(sum(before[v] != after[v] for v in inside), "moved")
```

```text output
[523, 473, 9004]
0 moved
```

### Rules

- The same three arguments always give the same answer, on every machine and after every restart.
- A visitor who is in the experiment at some traffic stays in it, on the same side, at every higher traffic.
- Two experiments are independent of each other: who gets the treatment in one says nothing about the other.
- `traffic=0` lets nobody in, and `traffic=1` everybody.

### Hints

<details>
<summary>Hint 1: how the experiment gets into the number</summary>

`bucket(visitor)` is the same for all experiments. Which text could you hash instead?

</details>

<details>
<summary>Hint 2: what goes wrong with a single number</summary>

Suppose that everybody with a number below `traffic` is in, and everybody below `traffic / 2` gets the treatment. Take a visitor with the number 0.07. Which side is it at 10 %, and which at 50 %?

</details>

<details>
<summary>Hint 3: two questions, two numbers</summary>

"Is this visitor in it?" and "which side?" are two questions. Give each one a number of its own, from two different texts.

</details>

## Explanation

The two numbers come from the texts `button/traffic/visitor-7` and `button/side/visitor-7`. The side does not depend on the traffic at all, so nobody can move. The first number is compared to a limit that only grows, so nobody falls out.

With a single number, all of the first control group would change sides on the way from 10 % to 50 %. Their purchases would then mix both buttons, and the result would be wrong without any warning.

Python's own `hash` is not fit for this: for texts, it gives other numbers after every restart, on purpose. And `visitor_id % 2` gives every experiment the same two halves, so the effect of one experiment shows up as a difference in the next one.

## Afterwards

<details>
<summary>Why is an experiment's side computed from a hash and not drawn at random on each visit?</summary>

The same visitor has to see the same version every time, on every server, without a table. A hash of the experiment and the visitor gives that.

</details>

<details>
<summary>Why does one need two hashes when the traffic is turned up later?</summary>

One says who is in the experiment, the other which side. With one number for both, the border between the sides moves with the traffic, and people change sides in the middle.

</details>
