---
name: systems-perf-timing-decorator
title: How long did that take?
tags: [python, decorators, performance]
difficulty: Beginner
---

## Statement

Before you make a program faster, you have to know where the time goes. Guesses about this are wrong astonishingly often. A decorator that measures any function costs nothing to use and saves the guessing.

Write `timed(func)`. It returns a new function with the same arguments. Called, it runs the old one and returns a pair: what the old function returned, and how many seconds it took, as a `float`.

### Example

```python
import time

@timed
def load(name, wait=0.05):
    """Reads a file, slowly."""
    time.sleep(wait)
    return name.upper()

result, seconds = load("data")
print(result, 0.05 <= seconds < 0.5, load.__name__, load.__doc__)
```

```text output
DATA True load Reads a file, slowly.
```

### Rules

- The clock must not run backwards or jump if somebody sets the time of the computer.
- The new function keeps the name and the description of the old one.
- Every call is measured by itself. An error in the old function comes out as it is.

### Hints

<details>
<summary>Hint 1: which clock</summary>

The module `time` has several. `time.time()` says what time it is, and it is set right now and then. Look for the one that is made for measuring short stretches.

</details>

<details>
<summary>Hint 2: any arguments</summary>

`def new(*args, **kwargs)` takes everything, and `func(*args, **kwargs)` hands it on.

</details>

## Theory

### Why one measurement is not enough

Run the same function twice, and the times differ. Other programs want the processor too, and the first call has to load things into memory that the second finds there already. Noise only ever makes a program slower and never faster than it can be. So measure several times and take the *smallest* number, not the mean. The module `timeit` does this.

### What a stopwatch does not see

A GPU works on its own. PyTorch hands over the work and goes on, so a stopwatch around `y = model(x)` measures the handing over. One has to wait before looking at the clock: `torch.cuda.synchronize()`. If a layer seems to take no time at all, and the next `print` takes a second, this is the reason.

For a whole program, a profiler is the better tool. `python -m cProfile -s cumtime program.py` lists all functions with their times.

## Explanation

`time.perf_counter()` has the finest steps and only runs forward. The number itself means nothing, only the difference of two of them.

Returning a pair changes what the function returns, so this decorator is for experiments. In a program that others use, one would write the time into a log and return the result as it is. Then the decorator can stay in place, and nobody notices.

`functools.wraps` copies the name and the description. For a decorator that measures, this matters doubly: a table of times in which every function is called `wrapper` helps nobody.

## Afterwards

<details>
<summary>With which clock do you measure how long a function takes, and why not with `time.time()`?</summary>

With `time.perf_counter()`. The other one is the time of day, which can be set, and then jumps.

</details>

<details>
<summary>You measure a function ten times. Which of the ten numbers do you report?</summary>

The smallest. Everything that disturbs a measurement makes it longer.

</details>

<details>
<summary>Why does a stopwatch around a layer on the GPU show too little?</summary>

The program only hands the work over and goes on at once. Wait for the GPU before you look at the clock.

</details>
