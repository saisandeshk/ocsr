---
name: perf-profiling
title: Was the time spent in it, or below it? (profiling)
tags: [performance, tools]
difficulty: Intermediate
---

## Statement

A program is slow, and a *profiler* has written down every call: which function, when it began, when it ended. The list says that `train` took 100% of the time. That is true and of no use, because `train` only calls others. For each function one wants to know two numbers: the time from its beginning to its end, with all that it has called, and the time that was spent in the function *itself*.

An event is a tuple `(name, start, end)`. All of them come from one thread, so two calls are either one inside the other, or one after the other. Write two functions.

- `profile(events)` returns a dictionary, name to `(calls, total, own)`. `calls` is how often the function was called. `total` is the time during which at least one call of it was open. `own` is the time in which it was itself at work, and no function that it had called.
- `gain(seen, name, factor)` answers the question behind all this. `seen` is a result of `profile`. If the function *itself* gets `factor` times as fast, and nothing else changes, how many times as fast is the whole program?

### Example

One step of a training. The largest totals are those of the functions that only call others. The own times show where the work is.

```python
events = [("step", 0, 100), ("forward", 5, 45), ("attention", 10, 40),
          ("softmax", 30, 38), ("backward", 45, 95), ("matmul", 50, 90),
          ("matmul", 12, 28)]
seen = profile(events)
for name, (calls, total, own) in sorted(seen.items(), key=lambda x: -x[1][2]):
    print(f"{name:10} {calls} {total:4} {own:4}")
for name in ("matmul", "attention"):
    print(name, round(gain(seen, name, factor=10), 2))
```

```text output
matmul     2   56   56
step       1  100   10
forward    1   40   10
backward   1   50   10
softmax    1    8    8
attention  1   30    6
matmul 2.02
attention 1.06
```

### Rules

- A function may call itself, directly or through others. The time of its inner calls is part of the outer one, and counts only once in `total`.
- The events may come in any order. If one call ends at the moment at which another begins, neither is inside the other.
- If two begin at the same moment, the longer one is the outer one. No two have the same beginning and the same end.
- `gain` measures the time of the whole program by what its functions did themselves, so gaps between calls do not count.

### Hints

<details>
<summary>Hint 1: who is open?</summary>

Go through the events by their beginning, and keep a stack of the calls that have not ended. The one on top is the caller of the next event.

</details>

<details>
<summary>Hint 2: own time</summary>

A call gives its whole length to its own function, and takes the same length away from its caller. If every call does that, what is left is right for all.

</details>

<details>
<summary>Hint 3: a function inside itself</summary>

If a call of the same function is on the stack already, the new one adds nothing to `total`.

</details>

## Theory

### What one can win

If a part of the program takes the share $p$ of the time, and gets $k$ times as fast, then the whole program is

$$\frac{1}{(1 - p) + p / k}$$

times as fast. That is *Amdahl's law*. For $p = 0.56$ and $k = 10$ this is 2, and even if the part took no time at all, it would only be 2.3. The rest of the program is the limit. So the own time of a function says how much there is to win, and it is worth looking at before one writes a single line.

## Explanation

Each event goes onto the stack once and leaves it once. The check whether a function is on the stack already is a search, which is fine as long as programs are not nested thousands of levels deep. A counter for each name would avoid it.

`cProfile` calls the two numbers `cumtime` and `tottime`, and the second one is the *own* time in spite of its name. A flame graph shows both at once: each call is a bar as long as its total, the calls below stand on top of it, and what is not covered is its own time.

Two warnings. A profiler that writes down each call makes small functions look slower than they are, because the writing takes longer than the call. One that looks a hundred times per second at what is running does not have this problem. And on a GPU the times of Python mean little: PyTorch hands over the work and goes on at once, and whoever asks for a result later seems to be the slow one.

## Afterwards

<details>
<summary>Total time and own time of a function: which one tells you where to begin?</summary>

The own time. A function with a large total and a small own time only calls others, and one of those is where the work is.

</details>

<details>
<summary>A function takes half of the time. How much faster can the program get if only this function is improved?</summary>

Twice as fast at most, even if the function took no time at all. The other half stays.

</details>
