---
name: theory-nfa-subset
title: In several states at once (from an NFA to a DFA)
tags: [automata, regular languages]
difficulty: Intermediate
---

## Statement

A search for a pattern has to guess. Is this 1 the third letter from the end, or do more letters follow? A *nondeterministic* automaton (NFA) is allowed to guess: for one state and one letter, it may have several next states. It accepts a word if at least one way through its states ends in a final one.

No machine can guess, but a program can follow all ways at the same time. It keeps the *set* of states in which the automaton could be now. There are only finitely many such sets, so each of them can become a state of a new automaton that never guesses (a DFA).

The moves are a dictionary `moves`: it takes a pair `(state, letter)` to the set of the next states. A pair that is missing has no next state. Write

- `accepts(moves, start, final, word)`: whether the automaton accepts the word. `start` is one state, `final` a set of states, and `word` a string.
- `determinize(moves, start, letters)`: the table of the new automaton, a dictionary. Its keys are the sets of states, as `frozenset`, that can be reached from `frozenset({start})` with some word over `letters`. The value of each is a dictionary that takes every letter to the next set, a `frozenset` as well.

`nth_from_end(n)` is given. It returns `(moves, start, final)` of an NFA for "the letter at place $n$ from the end is a 1", over the letters 0 and 1, with $n + 1$ states.

### Example

The NFA for "the second letter from the end is a 1" and its table. After that: how many states do both kinds need for a larger $n$?

```python
moves, start, final = nth_from_end(2)
print([w for w in ("0", "1", "10", "101", "0110")
       if accepts(moves, start, final, w)])
table = determinize(moves, start, "01")
for states in sorted(table, key=sorted):
    print(set(states), {letter: set(to) for letter, to in table[states].items()})
for n in (3, 6, 12):
    print(n + 1, len(determinize(*nth_from_end(n)[:2], "01")))
```

```text output
['10', '0110']
{0} {'0': {0}, '1': {0, 1}}
{0, 1} {'0': {0, 2}, '1': {0, 1, 2}}
{0, 1, 2} {'0': {0, 2}, '1': {0, 1, 2}}
{0, 2} {'0': {0}, '1': {0, 1}}
4 8
7 64
13 4096
```

### Rules

- The empty set is a state like the others if some word leads to it. From there, every letter leads to the empty set again.
- Sets that no word leads to are not in the table. The order of the keys does not matter.
- `accepts` returns `True` or `False`. It reads the word once, from left to right. Words with thousands of letters are tested, with an NFA that has two ways to go at each of them.
- `final` may contain `start`. Then the empty word is accepted.
- `moves` is not changed.

### Hints

<details>
<summary>Hint 1: one letter further</summary>

You are in one of the states 0 and 2, and read a 1. Where can you be now? Collect the next states of 0 and those of 2 in one set. Both functions need this step.

</details>

<details>
<summary>Hint 2: when does the table end?</summary>

Keep a list of sets that still need a row, with `frozenset({start})` as the first one. To make a row, compute the next set for each letter. Which of them have to go on the list?

</details>

## Theory

### Why the set is enough

Let $S(w)$ be the set of all states that the NFA can reach with the word $w$. If one more letter $a$ follows, then

$$S(wa) = \bigcup_{q \in S(w)} \text{moves}(q, a)$$

The right side needs $S(w)$ and $a$, and nothing else of $w$. So how one got there can be forgotten. An NFA with $k$ states has $2^k$ sets of states, which is a limit for the size of the table.

### Can the table be smaller?

For "place $n$ from the end is a 1", it has $2^n$ rows. A better construction does not help. Take two different words with $n$ letters. They differ at some place $i$, counted from the front. Append any $i - 1$ letters to both. Now the letter at place $i$ stands exactly $n$ from the end, so one of the long words has to be accepted and the other one not. If an automaton without guesses were in the same state after both short words, it would give the same answer for both long ones. So each of the $2^n$ words needs a state of its own.

This is the usual way to show what an automaton has to remember: find words that some ending tells apart. If there are infinitely many of them, no finite automaton will do.

## Explanation

Both functions are made of the same step. `accepts` makes only the sets that its word leads to, one after the other, and forgets them. `determinize` makes all of them in advance. Afterwards a letter costs one look into a table, but the table can be exponentially large. Programs like RE2 and `grep` do something in between: they make a row when it is first needed, and keep it.

A common mistake is to try one way after the other and to go back when it fails. With two ways at each letter, a word of 50 letters that does not match has up to $2^{50}$ of them. Python's `re` works like this, since it also offers patterns that no finite automaton can recognize. For a pattern such as `(a+)+b` and a text of many letters a, it takes twice as long for each further letter. If such a pattern stands in a server, a short text from outside can stop it.

Many forget the empty set. It is the state of "whatever comes now, it is too late", and without it the table has holes.

## Afterwards

<details>
<summary>What does one have to remember to run an NFA without guessing?</summary>

The set of states in which it could be now. The next letter turns this set into the next one, whatever came before.

</details>

<details>
<summary>How much larger can a DFA be than an NFA for the same language?</summary>

An NFA with k states can need up to 2 to the power of k. For "the letter at place n from the end is a 1", the NFA has n + 1 states and every DFA at least 2 to the power of n.

</details>

<details>
<summary>How do you show that an automaton without guesses needs at least so many states?</summary>

Find so many words of which any two are told apart by some ending: with it, one is accepted and the other is not. Each of these words needs its own state.

</details>
