---
name: verify-liveness
title: It can still happen. Will it ever? (liveness and fairness)
tags: [verification, concurrency, model checking]
difficulty: Mastery
---

## Statement

"Never are two threads in the lock at once" is a promise that a single moment can break, so one can [look at all moments](verify-interleavings). "Whoever waits for the lock will get it" is of another kind. However long a thread has waited, it may still get the lock in the next step. Only a run that goes on forever can break this promise. Your checker finds such runs. It also shows what the promise depends on: how fair the scheduler has to be.

A system has a first state and a function `moves(state)`, which gives all steps that are possible there as pairs `(thread, next state)`. A thread that can do nothing in a state does not occur. A *run* begins in the first state and goes on as long as any thread can do a step. Which one does it is up to the scheduler:

- with `"none"`, there is no rule;
- with `"weak"` fairness, a thread that from some moment on can *always* do a step does one again and again;
- with `"strong"` fairness, a thread that can do a step *again and again* does one again and again, even if there are moments in between in which it cannot.

Write three functions.

- `graph(start, moves)` returns a dictionary from each state that can be reached to the list of its steps.
- `trap(steps, states, fairness)` gets such a dictionary and a set of some of its states. It returns a set of states, all of them from `states`, such that a fair run can visit each of them again and again without ever leaving them. Or it returns `None` if there is no such set.
- `starves(start, moves, waits, fairness)` looks for a fair run in which, from some moment on, `waits(state)` is always true. It returns `(way, loop)`, two lists of steps: first the steps of `way`, and then those of `loop` again and again. If there is no such run, it returns `None`, and this is a proof.

### Example

Two threads want a lock again and again. Can thread 0 wait forever? In the first lock, whoever finds it free gets it, and a waiting thread spins. In the second one it sleeps while the lock is taken. In the third one, whoever begins to wait lets the other one go first (Peterson's lock).

```python
simple = lambda other, mine: other != "in"
polite = lambda other, mine: other == "out" or mine
locks = {
    "spins": lock(simple, spins=True),
    "sleeps": lock(simple, spins=False),
    "polite": lock(polite, spins=True),
}
start, waits = ("out", "out", 0), lambda state: state[0] == "waits"
for name, moves in locks.items():
    found = [starves(start, moves, waits, f) for f in ("none", "weak", "strong")]
    print(name, *("never" if run else "in the end" for run in found), sep=" | ")
way, loop = starves(start, locks["sleeps"], waits, "weak")
print([state[:2] for _, state in loop])
```

```text output
spins | never | never | never
sleeps | never | never | in the end
polite | never | in the end | in the end
[('waits', 'in'), ('waits', 'out'), ('waits', 'waits')]
```

In the last line, thread 1 enters, leaves and comes back, again and again. Thread 0 could enter each time in between, but not always. So weak fairness promises it nothing.

### Rules

- A step may lead to the same state. A thread that spins does such steps, and they count as steps.
- A state in which no thread can do anything is where a run ends. If it is in `states`, it is a trap on its own, for each kind of fairness, and its `loop` is `[]`. A state from which a step leads only out of `states` is none.
- What a thread *can* do is seen from all its steps in the whole graph, also from those that lead out of `states`.
- Any right answer is accepted. The first step of `way` begins in `start`, and `way` is `[]` if `start` is in the loop already. The loop begins where the way ends, and comes back to that state. `waits` is true in all states of the loop. If the loop is repeated forever, the run is fair.
- States can be used as keys of a dictionary, and there are finitely many. There may be some thousands in a row, too many for a function that calls itself for each step.
- `steps` and `states` are not changed.

### Hints

<details>
<summary>Hint 1: which states can be visited again and again?</summary>

If a run visits two states again and again, there is a way from each to the other. So look at the strongly connected parts of the graph that `states` form. `components`, which is given, yields them. Which of them allow a run that never leaves, and which are only passed?

</details>

<details>
<summary>Hint 2: who is passed over?</summary>

For one part, collect the threads that have a step inside it, and for each state the threads that have any step. Weak fairness is about threads that can do something in *all* states of the part, strong fairness about those that can in *one* of them. Compare with the threads that have a step inside.

</details>

<details>
<summary>Hint 3: a part that is not fair is not the end</summary>

With strong fairness, suppose that thread 2 can do something in one state of the part, but only by leaving. A run that stays must avoid this state. What is left may still contain a trap. With weak fairness, can a smaller part be better than the larger one?

</details>

<details>
<summary>Hint 4: the loop has to be fair itself</summary>

Going around on any loop in the trap is not enough. Go from one task to the next with a breadth-first search: for each thread a step of its own, and at the end back to the beginning. With weak fairness, a visit to a state in which the thread can do nothing is enough.

</details>

## Theory

### Why a loop is enough

A run without an end in a graph with finitely many states visits some of them infinitely often. Between two of these it goes back and forth again and again, so there are ways in both directions, and all of them lie in one strongly connected part. The other way around, in such a part you can go around so that every state and every step is used, and then begin again. So there is a run that waits forever if and only if there is a way into a loop like this. A promise about infinitely many moments has become a question about a finite graph.

### Why strong fairness has to look deeper

Let $P$ be a strongly connected part, and $t$ a thread without a step inside $P$.

With weak fairness, the run in $P$ is not allowed if $t$ can do something in *all* states of $P$. Then it can also do so in all states of any smaller part, and has no step there either. Nothing in $P$ helps.

With strong fairness, it is not allowed if $t$ can do something in *some* state of $P$. A smaller part may be without this state. So remove all states in which such a thread can do something, and look for the strongly connected parts of the rest. Each time, these threads can do nothing any more in what is left. So this happens at most once per thread.

## Explanation

Tests cannot find this kind of mistake. When you stop a test, the waiting thread can still get its turn in the next moment. Only the loop shows that it need not.

The three locks need three kinds of scheduler. The simple lock that spins is never safe: thread 0 does its steps, and each of them comes at the wrong moment, so even strong fairness is satisfied. If the thread sleeps, it is ready again and again, and strong fairness gives it the lock. But a real scheduler looks at a thread now and then and does not promise that. The polite lock needs only what every scheduler offers: whoever is ready all the time gets a turn. This is what one wants of an algorithm. Linux has replaced its simple spin lock for this reason, first by one in which each thread takes a number.

The most frequent mistake is in the loop of `starves` for strong fairness. It has to contain a step of each thread that can do something *anywhere* on it, and not only a moment at which the thread can do nothing. This would be enough for weak fairness. A test that follows the run step by step finds the difference.

Promises of the first kind are called safety, and those of the second kind liveness. Every promise about runs can be written as one of each. Checkers such as SPIN and TLC, the one for TLA+, work with both. They take the promise as a formula, turn its opposite into a small automaton, and look for a fair loop in the product of the two graphs. Checking liveness is slower for them than checking safety, because the loop has to be found in the whole graph, not a single bad state.

## Afterwards

<details>
<summary>What is the difference between safety and liveness?</summary>

Safety says that something bad never happens. A single moment breaks it. Liveness says that something good happens in the end. Only a run that goes on forever without it breaks it, so no test that ends can.

</details>

<details>
<summary>What do weak and strong fairness promise?</summary>

Weak: whoever is ready all the time from some moment on gets a turn. Strong: whoever is ready again and again gets a turn, even with breaks in between.

</details>

<details>
<summary>How does a checker prove that nobody waits forever?</summary>

It looks at the graph of all states in which somebody waits. If no strongly connected part of it allows a fair loop, every fair run leaves these states in the end.

</details>
