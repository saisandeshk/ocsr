---
name: fuzz-new-coverage
title: Did this input go anywhere new? (coverage)
tags: [security, testing, fuzzing]
difficulty: Beginner
---

## Statement

A *fuzzer* feeds a program with millions of strange inputs and waits for a crash. Nearly all of them do what thousands before them did. The few that reach a new corner of the program are worth keeping, because small changes of them may lead further. So the fuzzer needs a quick answer to one question: did this input do anything that none did before?

A program consists of *blocks*, pieces of code without a branch. A run leaves a *trace*, the list of the blocks in the order in which they were entered, such as `["start", "loop", "loop", "end"]`. To know which blocks were reached is not enough. One looks at the steps from block to block, the *edges*, and at how often each was taken.

- `bucket(count)` puts the number of times into one of eight classes, and returns the smallest number of the class: 1, 2, 3, 4 (for 4 to 7), 8 (for 8 to 15), 16 (for 16 to 31), 32 (for 32 to 127) and 128 (for 128 and more).
- `features(trace)` returns a set of tuples `(before, after, bucket)`, one for each edge of the trace, with the bucket of how often it was taken. The first block of a trace is entered from outside, and this is an edge as well, with `None` as `before`.
- `interesting(traces)` goes through a list of traces in their order. It returns the positions of those that have at least one feature that no earlier trace had.

### Example

Two traces with the same blocks, and a loop that runs once, twice, and so on up to a thousand times.

```python
one = ["read", "check", "store", "end", "read", "end"]
two = ["read", "check", "store", "end"]
print(set(one) == set(two), sorted(features(one) - features(two)))
loops = [["start"] + ["loop"] * n + ["end"] for n in range(1, 1001)]
kept = interesting(loops)
print(len(kept), kept)
```

```text output
True [('end', 'read', 1), ('read', 'end', 1)]
9 [0, 1, 2, 3, 4, 8, 16, 32, 128]
```

Of a thousand inputs, nine are kept.

### Rules

- `count` is at least 1.
- An empty trace has no features, and is never interesting.
- The first trace that is not empty is always interesting.
- Blocks can be strings or numbers, or anything else that can be in a set.
- The traces are not changed. There may be many thousands of them, so do not compare each one with all earlier ones.

### Hints

<details>
<summary>Hint 1: neighbors in a list</summary>

`itertools.pairwise(trace)` gives all pairs of neighbors. What has to stand in front of the trace, so that the first edge comes out as well?

</details>

<details>
<summary>Hint 2: counting</summary>

`collections.Counter` counts the edges in one go. Only after that is a bucket known.

</details>

<details>
<summary>Hint 3: what was seen so far</summary>

Keep one set with all features of all traces up to now. When is a trace new, said in terms of two sets?

</details>

## Theory

### Why edges, and not blocks

Think of an `if` without an `else`. The block inside is reached, and so is the one after it. By blocks, everything has been seen. But the way that jumps over the `if` was never taken, and the mistake may lie there: a variable that is only set inside. The edges tell the two ways apart.

### Why classes, and not counts

If only *whether* an edge was taken counted, then a loop that runs 200 times would look like one that runs twice. But many mistakes need many rounds, for example until an array is full. If the exact count counted, then every length of an input would be something new, and the fuzzer would keep them all.

The classes are a compromise. Small counts matter one by one, large ones roughly by doubling. Each edge can bring something new eight times at most, and so the collection cannot grow without a limit.

## Explanation

In the example, the edge from `loop` to `loop` is taken $n - 1$ times. For $n = 1$ it does not occur. Then each of its eight classes is new once, which makes nine kept traces. Without classes, all thousand would be kept, and without counts, two.

This is how AFL sees a program, a fuzzer from 2013 that found mistakes in nearly every program that reads files. The classes are its own. It gives each block a random number when the program is compiled, and counts the edges in an array of 65,536 bytes, at the place `(before >> 1) ^ after`. Two edges can share a place. This makes it a little blind and very fast, and the shift makes sure that the edge from A to B is not that from B to A.

A feature is new or not regardless of the *whole* trace. One could also ask whether this set of features has occurred before. Then a new combination of old edges would count, and there are far too many of those.

What to do with the kept inputs is the subject of [the fuzzer itself](fuzz-coverage-guided).

## Afterwards

<details>
<summary>Why does a fuzzer keep some inputs and forget the others?</summary>

It keeps those that made the program do something new. Small changes of them are more likely to get further than new random inputs.

</details>

<details>
<summary>What do edges show that blocks do not?</summary>

Which way one came. For an `if` without an `else`, all blocks can be reached without ever jumping over it.

</details>

<details>
<summary>Why are the counts of edges put into classes?</summary>

So that a loop that runs much longer counts as new, but not each single number of rounds.

</details>
