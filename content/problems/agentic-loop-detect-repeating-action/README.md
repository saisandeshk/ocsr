---
name: agentic-loop-detect-repeating-action
title: "Notice that an agent goes in circles"
tags: [agents, loops, monitoring]
difficulty: Intermediate
---

## Statement

An agent that is stuck often does not stop. It reads the same file again, or it changes a line, runs the test, changes the line back, runs the test, and goes on like this until its [budget](agentic-loop-stop-step-time-budget) is gone. You can notice this in the log long before. An action is a tuple `(tool, input)`, and two actions are the same if both parts are equal.

- `detect_repeating_action(actions, window, repeat_threshold)` watches single actions. It returns the first step, counted from 1, at which the action of this step stands `repeat_threshold` times among the last `window` actions, itself included. If there is none, it returns `None`.
- `repeated_block(actions, times)` looks at the end of the log for a circle of any length. It returns the smallest length `p` for which the last `p * times` actions are one block of `p` actions, `times` times in a row. If there is none, it returns `None`.

### Example

The agent edits, tests, undoes and tests again, three times over. The first function notices the test, which comes back most often. The second one finds the whole circle of four.

```python
edit, undo, test = ("edit", "a.py"), ("undo", "a.py"), ("run", "tests")
log = [("read", "a.py")] + [edit, test, undo, test] * 3
print(len(log))
print(detect_repeating_action(log, window=6, repeat_threshold=3))
print(repeated_block(log, times=3))
print(repeated_block(log + [("read", "b.py")], times=3))
```

```text output
13
7
4
None
```

### Rules

- The same tool with another input is another action.
- `repeat_threshold` is at least 1 and `times` at least 2. Both functions work for an empty log and for one that is shorter than the window.
- `repeated_block` only looks at the end. A circle that the agent has left again is no reason to stop it.
- The log stays as it was.

### Hints

<details>
<summary>Hint 1: a window that moves</summary>

At step `i` you need the last `window` actions up to and with `i`. Which slice of the log is that at the beginning, when there are fewer?

</details>

<details>
<summary>Hint 2: try the lengths</summary>

You are looking for the smallest `p`. How long can a block be at most, if it has to fit `times` times into the log?

</details>

<details>
<summary>Hint 3: a block and the one after it</summary>

Take the last `p * times` actions. If they are the same block again and again, each action equals the one `p` places later. Which two slices of the same list do you have to compare?

</details>

## Explanation

The first function is a sliding window. A `deque` with `maxlen=window` drops the oldest action by itself. The window is needed, because in a long run it is fine to read the same file at step 3 and at step 80.

A single action that comes back does not always mean trouble: running the tests after each change is good work. The second function is stricter. It asks whether everything repeats, in the same order. Comparing a list with itself, shifted by `p`, tests all neighbors at once: if `tail[p:] == tail[:-p]`, the first block equals the second, the second the third, and so on.

The smallest `p` comes first in the loop, so that `A A A A` is a circle of length 1 and not of length 2.

What to do when it happens is a decision of its own. Stopping is the safe one. Often it is enough to tell the model in the next observation that it has done the same thing three times and must try something else. The inputs have to be brought into one form first, or two spaces instead of one would hide a repetition. And some agents repeat themselves in other words. For those you need a comparison of meaning, or a look at whether the state of the work has changed at all.

## Afterwards

<details>
<summary>How do you test whether a list consists of one block of length p, repeated?</summary>

Compare it with itself, shifted by `p`: `tail[p:] == tail[:-p]`.

</details>

<details>
<summary>Why is a repeated action only counted within a window?</summary>

In a long run, doing the same thing again much later is normal. Many times within a few steps is not.

</details>
