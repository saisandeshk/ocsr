---
name: algorithms-count-distinct
title: How many different visitors, if you can remember only 256 numbers? (distinct elements)
tags: [streaming, hashing, estimation]
difficulty: Advanced
---

## Statement

A website has a hundred million page views a day. How many different people were there? The exact answer needs a list of everybody who has been seen. An estimate that is typically off by 6% needs 256 numbers, however many visitors come. And two such summaries can be joined: Monday's and Tuesday's together give the visitors of both days, with nobody counted twice.

A hash function gives each name a place between 0 and 1 that looks random, and always the same one for the same name. Whoever comes a hundred times lands on the same place a hundred times. So $n$ different names are $n$ random places. If there are many, they lie close together, and the smallest ones are very small. Keep the $k$ smallest different places. If the largest of them is $u$, then the estimate is

$$n \approx \frac{k - 1}{u}$$

Write a class `Distinct`.

- `Distinct(k)` is an empty summary that keeps at most `k` places.
- `add(name)` takes note of a text.
- `count()` returns the estimate, a float. As long as fewer than `k` different places were seen, it is their exact number.
- `merge(other)` returns a *new* summary: the one that would have come out if all names of both had been added to it.
- `overlap(other)` estimates which share of the names that are in at least one of the two is in both. Take the `k` smallest places of both together. The result is the share of them that *each* of the two summaries has kept.

`place(name)` is given.

### Example

100,000 page views on each of two days. On each day, every view comes from one of 30,000 people, and 10,000 of them are the same on both days.

```python
rng = np.random.default_rng(0)
days, seen = [Distinct(256), Distinct(256)], [set(), set()]
for day, first in enumerate((0, 20_000)):
    for i in rng.integers(first, first + 30_000, size=100_000):
        days[day].add(f"user:{i}")
        seen[day].add(i)
a, b = days
print(len(seen[0]), round(a.count()), len(seen[1]), round(b.count()))
print(len(seen[0] | seen[1]), round(a.merge(b).count()))
print(round(len(seen[0] & seen[1]) / len(seen[0] | seen[1]), 3),
      round(a.overlap(b), 3))
```

```text output
28912 28914 28891 27701
48519 43818
0.191 0.168
```

The three estimates of a number are 0%, 4% and 10% off. With 1,024 places in place of 256, the typical error is half as large.

### Rules

- $k \ge 2$, and both summaries in `merge` and `overlap` have the same `k`.
- A summary never holds more than `k` places, and it does not store the names.
- With exactly `k` places, `count` already uses the formula.
- `overlap` of two empty summaries is `0.0`.
- `merge` and `overlap` change neither of the two. What is added to one of them later does not change the merged one.
- `add` has to be fast for a name that changes nothing. 200,000 names are tested.

### Hints

<details>
<summary>Hint 1: most names change nothing</summary>

When `k` places are kept, a new one matters only if it is smaller than the largest of them. How can you look that up without searching?

</details>

<details>
<summary>Hint 2: a sorted list</summary>

`bisect.insort` puts a number into a sorted list, and `bisect.bisect_left` finds where it is or would be. The largest one stands at the end.

</details>

<details>
<summary>Hint 3: joining two lists</summary>

Which places would be kept if all names of both had come to a single summary? Could a place that one of the two has thrown away be among them?

</details>

## Theory

### Where the formula comes from

Throw $n$ random points onto the line from 0 to 1. On average they cut it into $n + 1$ equal pieces, so the $k$-th smallest lies at $\frac{k}{n+1}$. That suggests $n \approx k/u$. The mean of $1/u$ is a little larger than one over the mean of $u$, though. The exact calculation, with the density $\frac{n!}{(k-1)!\,(n-k)!}\, u^{k-1} (1-u)^{n-k}$ of the $k$-th smallest, gives

$$\operatorname{mean}\frac{1}{u} = \frac{n}{k-1}$$

So $(k-1)/u$ is right on average, for each $n \ge k$.

How far is it off? The typical relative error is about $1/\sqrt{k-2}$. It does not depend on $n$:

| k | typical error |
| --- | --- |
| 64 | 13% |
| 256 | 6% |
| 1,024 | 3% |
| 10,000 | 1% |

### Why joining loses nothing

Take the $k$ smallest places of all names of both days. Each of them comes from a name of Monday or of Tuesday, and is among the $k$ smallest of that day too. So it has been kept. What was thrown away had $k$ smaller ones on its own day already.

For the same reason, `overlap` can tell whether a name was there on both days. If a place is among the $k$ smallest of both together, and its name was there on Monday, then Monday has kept it. The $k$ smallest are a random sample of all different names, and one looks at how many of them were there twice.

## Explanation

The hash does the work. It makes equal names equal and spreads different ones evenly, whatever they look like. So the estimate does not depend on the order in which the names come, nor on how often each of them does. A random sample of the *views* could not do that: whoever comes often would be in it more often.

A frequent mistake is to forget that a place may be there already. Then a frequent visitor fills the list alone. Another one is to work with a new random hash in each program. Python does that with `hash("text")` for each start. Then summaries from two machines cannot be joined.

Databases mostly use a relative, *HyperLogLog*. It keeps only the number of leading zeros of the hashes, a few bits for each of about two thousand groups, and so gets to an error of about 2% with 1.5 kB. For counting and joining, it is the thriftier one. The list of the smallest places can say more, such as the overlap. It is known as *KMV* or, in a refined form, as theta sketch.

## Afterwards

<details>
<summary>How does one estimate the number of different names from the k smallest hashes?</summary>

If the hashes lie between 0 and 1 and u is the k-th smallest, the estimate is (k − 1) / u. The more names there are, the smaller u is.

</details>

<details>
<summary>Why does it not matter how often somebody comes?</summary>

The same name always has the same hash, and a place that is there already is not added again.

</details>

<details>
<summary>How many numbers must be kept for an error that is half as large?</summary>

Four times as many. The error shrinks with the root of k. How many names there are makes no difference.

</details>
