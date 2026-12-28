---
name: perf-cython-vs-python
title: Measure something that is shorter than the clock can see
tags: [performance, measuring]
difficulty: Intermediate
---

## Statement

Is the version in C really faster than the one in Python, and by how much? One call of either takes a millionth of a second. A clock that is read before and after it mostly measures itself, and now and then the operating system runs something else in between, and the call seems to take a thousand times as long. Whoever measures once can prove anything.

Two ideas make a measurement out of it. Many calls in a row take long enough for any clock. And if this is repeated a few times, the *smallest* time is the best one, since disturbances can only make a program slower, and never faster.

`f` is a function without arguments, and `clock` one that returns the time in seconds. Write three functions.

- `total(f, calls, clock)` returns the seconds for `calls` calls of `f` in a row. It reads the clock twice, once before the first call and once after the last one.
- `enough_calls(f, clock, least)` finds out how many calls are needed: it tries 1, 2, 5, 10, 20, 50, 100, 200, and so on, and returns the first number for which `total` is at least `least` seconds.
- `seconds_per_call(f, clock, least, repeats)` finds this number, then measures so many calls `repeats` times, and returns the smallest of these times, divided by the number of calls.

### Example

`Machine` is given, so that everybody gets the same numbers. Its clock ticks once in a millisecond, and after every 23,000 calls something else runs for 5 milliseconds. A call takes 3 microseconds.

```python
machine = Machine(tick=1_000_000, every=23_000, pause=5_000_000)
f = lambda: machine.work(3_000)
print("one call:", total(f, 1, machine.clock))
calls = enough_calls(f, machine.clock, least=0.02)
print("calls that are needed:", calls)
times = [total(f, calls, machine.clock) / calls for _ in range(5)]
print("mean:  ", round(sum(times) / 5 * 1e6, 2), "microseconds")
best = seconds_per_call(f, machine.clock, least=0.02, repeats=5)
print("lowest:", round(best * 1e6, 2), "microseconds")
```

```text output
one call: 0.0
calls that are needed: 10000
mean:   3.2 microseconds
lowest: 3.0 microseconds
```

### Rules

- `seconds_per_call` measures anew after it has found the number of calls. The attempts before that do not count.
- The usual clock is `time.perf_counter`, as the starter says.
- `least` is above 0, and `calls` and `repeats` are at least 1.

### Hints

<details>
<summary>Hint 1: 1, 2, 5, and again</summary>

The numbers are 1, 2 and 5 times a power of ten. Two loops give them in order, or one that goes from each number to the next.

</details>

<details>
<summary>Hint 2: what may stand between the two readings</summary>

Nothing but the loop and the calls. Whatever else happens there is measured as well.

</details>

## Theory

### Why the smallest, and not the mean?

A measured time is the true time and something on top: an interrupt, another program, a cache that has to be filled. What is on top is never negative. So all measurements lie above the truth, the smallest one is the closest, and more of them can only bring it closer. The mean contains the disturbances of the whole hour, and does not settle down.

That holds for programs that do the same each time. For a service with changing requests, the slow ones are what its users notice, and there one looks at [percentiles](inf-batch-latency-percentiles).

### Why at least a certain time?

If the clock ticks once in a millisecond, a measurement can be wrong by up to one tick. For 20 milliseconds, that is 5%. Longer runs make it smaller. The first calls also have a price that later ones do not: the caches are empty, and files have to be loaded. The attempts to find the number of calls take care of that.

## Explanation

This is what `timeit` does: `python -m timeit` tries 1, 2, 5, 10, … until 0.2 seconds are reached, and prints the best of five. In Jupyter it is `%timeit`, which prints the mean with its spread, and there it pays to look at the spread.

The loop itself is measured too. A round of it takes some 15 nanoseconds in Python, so nothing below that can be measured in this way. One can measure an empty function as well and subtract it.

When you compare two versions, check first that both return the same, and give both an input of the size that counts. For ten numbers, a call into NumPy or C costs more than it saves, because each call has to turn Python's objects into C's numbers. For a million, it is a hundred times faster.

## Afterwards

<details>
<summary>Why is the smallest of several times a better answer than their mean?</summary>

Disturbances can only make a program slower. The smallest time is the one with the fewest of them.

</details>

<details>
<summary>How do you measure a function that takes a millionth of a second?</summary>

Call it so often that all calls together take long enough for the clock, a fifth of a second for example, and divide by the number of calls.

</details>
