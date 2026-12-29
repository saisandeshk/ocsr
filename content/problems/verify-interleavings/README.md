---
name: verify-interleavings
title: Every order in which two threads can run (model checking)
tags: [verification, concurrency, model checking]
difficulty: Intermediate
---

## Statement

A program with two threads passes its test a thousand times, and fails in the night. The steps of the threads mix in a new way in each run, and the test has seen a few of these orders. A *model checker* goes through all of them. It either finds one that goes wrong and shows it to you, or there is none.

The memory is a dictionary from names to values. A thread is a list of *steps*. A step is a function that gets the memory and returns the new one, or `None` if the thread has to wait now. A step cannot be interrupted, and between two steps any other thread may go on. After its last step a thread is finished.

A *situation* consists of how many steps each thread has done, a tuple called `places`, and the memory. A *way* to it is a tuple with the numbers of the threads in the order in which they did a step.

Write two functions.

- `reachable(threads, memory)` is a generator of all situations that any order leads to from this memory. For each it yields `(places, memory, way)` with the shortest way there. Each situation comes once, however many ways lead to it.
- `find(threads, memory, bad)` looks for a situation in which something is wrong. `bad(places, memory)` says whether one is bad. A situation is *stuck* if some thread is not finished and no thread can do a step. The result is `("bad", way)` or `("stuck", way)` for the first one that `reachable` gives, or `None` if there is none.

### Example

Two threads add 1 to `n`. Each reads it into a variable of its own, and then writes the sum. Can the result be 1?

```python
def counts(t):
    return [
        lambda m: {**m, f"r{t}": m["n"]},
        lambda m: {**m, "n": m[f"r{t}"] + 1},
    ]

threads, memory = [counts(0), counts(1)], {"n": 0, "r0": 0, "r1": 0}
print(find(threads, memory, lambda places, m: places == (2, 2) and m["n"] == 1))

steps = [lambda m: {"n": m["n"] + 1}] * 10
print(sum(1 for _ in reachable([steps, steps, steps], {"n": 0})))
```

```text output
('bad', (0, 1, 0, 1))
1331
```

It can, if thread 0 reads, thread 1 reads, and then both write. In the second part, three threads do ten steps each. There are 5,550,996,791,340 orders, and all of them together pass through 1,331 situations.

### Rules

- The beginning, with no step done, is a situation too, with the way `()`.
- The situations come in the order of the length of their ways. Of several shortest ways, take the one that comes first when they are compared as tuples, and situations with ways of the same length come in this order too.
- Two situations are the same if the places are equal and the memory has the same values.
- A situation that is bad and stuck is `"bad"`. If all threads are finished, it is not stuck.
- A step returns a new dictionary, or the same one if nothing changes. All values in the memory can be put into a set.

### Hints

<details>
<summary>Hint 1: a search in a graph</summary>

The situations are the points of a graph, and each step leads from one to another. Which search in a graph finds the shortest way to each point? Which order does it give if it always tries thread 0 first?

</details>

<details>
<summary>Hint 2: has it been here before?</summary>

A dictionary cannot be put into a set. `frozenset(memory.items())` can, and it is equal for equal dictionaries, whatever their order.

</details>

<details>
<summary>Hint 3: who can go on?</summary>

Both functions have to know which threads can do a step in a situation, and what comes out. Make that a function of its own: it leaves out threads that are finished, and those whose step returns `None`.

</details>

## Theory

### Situations, not orders

Two threads with $k$ steps each have $\binom{2k}{k}$ orders, and this grows about like $4^k$. But what happens next depends only on where the threads are and what is in the memory, and not on how they got there. So each situation needs to be looked at once. If the memory depended only on the places, there would be $(k+1)^2$ of them.

It is still a lot for real programs: the number of situations is multiplied with each thread and each variable. This is called *state explosion*, and much of the work on model checkers goes into looking at fewer situations without missing a mistake.

### Three ways to let only one in

Only one thread at a time may be in some part of the program. Each has a flag, 0 at the start, and sets it back to 0 when it leaves.

- *Wait until the other flag is 0, then set your own.* Both look at the same time, both see 0, both go in. The checker finds it in four steps.
- *Set your own flag, then wait until the other one is 0.* Both set their flags, and both wait forever. Two steps.
- *Set your own flag, give the turn to the other thread, then wait until the other flag is 0 or the turn is yours.* The checker finds nothing. This is the algorithm of Gary Peterson, from 1981.

The third one looks as innocent as the first two. If one exchanges its first two steps, it lets both in.

## Explanation

It is a breadth-first search, and the only special thing about it is that the graph is made while one walks through it. Since the shortest ways come first, the mistake that is reported is one with as few steps as possible. That matters, because somebody has to read it.

`reachable` is a generator, so `find` stops the search as soon as something is found. The way is stored with each situation, which is short here. For long ways one stores only where each situation came from.

What the checker says holds for the model: these steps, these threads, this memory at the start. If a line such as `n = n + 1` is written as one step, the checker cannot find what happens in its middle. A real processor may also exchange two writes of one thread, so Peterson's algorithm needs special instructions there.

SPIN and the checker for TLA+ are tools that work like this. Amazon has described how TLA+ found mistakes in the design of its storage and database services. The shortest way to one of them had 35 steps.

## Afterwards

<details>
<summary>What does a model checker do that a test of a program with threads cannot do?</summary>

It goes through all orders in which the steps can mix, and not only those that happen to occur. If it finds nothing, there is nothing, in this model.

</details>

<details>
<summary>Why does it not need to try every order one by one?</summary>

What comes next depends only on the places of the threads and the memory. Many orders lead to the same situation, and it is looked at once.

</details>

<details>
<summary>Two threads set their own flag and then wait for the other flag to be 0. What can go wrong?</summary>

Both set the flag before one of them has looked. Then both wait forever.

</details>
