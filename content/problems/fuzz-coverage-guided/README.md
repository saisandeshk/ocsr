---
name: fuzz-coverage-guided
title: Four letters that chance never finds (a coverage-guided fuzzer)
tags: [security, testing, fuzzing]
difficulty: Advanced
---

## Statement

`read_picture` in the starter reads a small picture format, and there is a mistake in it. It shows only if the data begin with the four letters `PIC!` and the numbers after them are of a certain kind. For random data, the four letters alone come up once in $256^4$ tries, that is four billion. Your fuzzer will find the mistake in some thirty thousand.

The trick is to look inside. A program that is fuzzed says at certain points that it got there, by calling the function `reach` with the number of the point. When an input reaches a point that none has reached before, it is worth keeping. After that, one changes the kept inputs and no longer the first one. So the letters are found one by one.

Write two functions.

- `observe(target, data)` runs `target(data, reach)`, with a function `reach` that you make. It returns the pair `(points, crashed)`: a `frozenset` of all numbers with which `reach` was called, and `True` if the target raised an exception.
- `fuzz(target, seeds, budget, rng)` returns a `Found`, which is given: the input that crashed the target or `None`, the number of runs, and the *corpus*, a list of all kept inputs. It works like this:
  1. Run each seed, in order. All of them go into the corpus.
  2. Then again and again: choose one input of the corpus with `rng.choice(corpus)`, change it with `mutate(data, rng)`, and run the result. If it reaches a point that no run before it has reached, put it at the end of the corpus.
  3. Stop at the first crash, or after `budget` runs. The seeds count as runs too.

`mutate` is given. It replaces, inserts or removes one random byte.

### Example

`all_at_once` is the same reader, but it compares the four letters in one step, and reports only what comes after them.

```python
def all_at_once(data, reach):
    reach(0)
    if data[:4] == b"PIC!":
        read_picture(data, reach)

for target in (read_picture, all_at_once):
    found = fuzz(target, [b"hello!"], 60_000, random.Random(2))
    print(found.runs, found.crash)
    print(found.corpus)
```

```text output
23596 b'PIC!\x80lo!'
[b'hello!', b'Pello!', b'PIello!', b'PICllo!', b'PIC!llo!']
60000 None
[b'hello!']
```

The corpus shows how the fuzzer got there. With `all_at_once`, there is nothing to hold on to.

### Rules

- `rng` is a `random.Random`. Nothing else draws from it than `rng.choice` and `mutate`, in this order. So the same `rng` gives the same result each time.
- An input that crashes ends the search at once. It is returned, and does not go into the corpus. This holds for seeds as well, and then the corpus has the seeds before it.
- Every `Exception` counts as a crash. The points that were reached before it are in `points`.
- If `budget` is smaller than the number of seeds, only so many of them are run.
- There is at least one seed and a budget of at least 1. The list of the seeds is not changed.

### Hints

<details>
<summary>Hint 1: a function that collects</summary>

`reach` gets a number and puts it into a set. Such a function exists already: the method `add` of the set.

</details>

<details>
<summary>Hint 2: two sets</summary>

One set holds all points that were ever reached. A run is new if its points are not a subset of it. What do you do with this set after each run?

</details>

<details>
<summary>Hint 3: seeds and children in one loop</summary>

A loop over `range(budget)` can take care of both: as long as there are seeds, it takes the next seed, and later a changed input. What differs is only whether the input is kept without a condition.

</details>

## Theory

### Why four billion become thirty thousand

A new input is made by changing one byte. To find the first letter, the right byte must be chosen and be replaced by the right one of 256 values. That needs a few thousand tries. Without coverage, all four letters would have to be right in the same try. With it, the first success is kept, and the second letter needs a few thousand tries again. The number of tries is a *sum* over the letters,

$$4 \cdot 256 \cdot k \quad \text{and not} \quad 256^4,$$

where $k$ stands for how rarely the right kept input, the right place and the right kind of change are chosen. Here there are 2.5 kept inputs in the mean, 7 places, and 3 of 4 changes will do. So $k$ is about $2.5 \cdot 7 \cdot \frac{4}{3} \approx 23$, and the letters take about 24,000 runs. The rest goes into finding a width and a height that do harm.

The corpus is a ladder. Each rung is an input that got a bit further than those before. This is why `all_at_once` cannot be climbed: between nothing and all four letters, there is no rung.

### What the mistake is

The reader keeps the number of pixels in one byte, as a program in C might do: `(width * height) % 256`. For a picture of 16 by 16, this gives 0. Then it asks whether there are enough data for 0 pixels, and that is always so. After that it goes to the last of the 256 pixels. In C, it would now read what lies behind the picture in memory. This kind of mistake, a size that wraps around, has been behind many holes in programs that read pictures. The check is there, and it checks the wrong number.

## Explanation

The order of the steps matters in one place: a crash is looked at before the new points are. Otherwise the crashing input would be put into the corpus. A fuzzer that goes on after a crash would then change it again and again, and find the same mistake a thousand times.

Real fuzzers have the same loop, and most of the work goes into three things around it.

*Rungs.* Compilers can split a comparison of four bytes into four comparisons. Or the fuzzer watches the comparisons, sees that the program wanted `PIC!`, and puts that into the input. With this, `all_at_once` falls quickly.

*Choice.* Here, each kept input is chosen equally often. Better is to give more tries to those that are short, quick and reach rare points.

*Speed.* AFL++ and libFuzzer do thousands of runs per second on each core, since the target is not started anew each time.

What "crash" means is up to you as well. In C, reading one byte too far often goes unnoticed. So one compiles the target with AddressSanitizer, which stops at the first wrong access. A fuzzer finds only what something complains about.

A crash is then made small by [leaving out what is not needed](fuzz-shrink-input), and becomes a test. How real fuzzers count what is new is [a problem of its own](fuzz-new-coverage).

## Afterwards

<details>
<summary>Why does a fuzzer that sees the coverage find a word of four letters, and a blind one does not?</summary>

It keeps the input with the first right letter and goes on from there. The tries for the letters add up. For the blind one they multiply.

</details>

<details>
<summary>Which comparison is hard for such a fuzzer, and what helps?</summary>

One that compares many bytes in a single step, since no part of a success can be seen. It helps to split it, or to take the wanted value from the comparison.

</details>

<details>
<summary>A fuzzer ran for a week and found nothing. Is the program correct?</summary>

No. It has only shown that these inputs did not crash it. Parts may never have been reached, and wrong results that do not crash are not seen at all.

</details>
