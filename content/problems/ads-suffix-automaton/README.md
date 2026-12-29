---
name: ads-suffix-automaton
title: Fifty million substrings in twenty thousand points (suffix automaton)
tags: [strings, automata, data structures]
difficulty: Mastery
---

## Statement

A text of 10,000 letters has up to 50 million different substrings. There is a small graph that contains all of them. You walk through it letter by letter, and after a pattern of ten letters you know how often it occurs, however long the text is. Search in genomes and the detection of copied passages rest on structures like this one.

The idea is a question. At which places does a substring *end* in the text? In `"abcbc"`, both `"bc"` and `"c"` end at the places 3 and 5, counted from 1. Whatever comes after one of them comes after the other too, so nobody has to tell them apart. All substrings with the same set of ends form one class, and each class is a point of the graph.

Write a function and a class.

- `classes(text)` finds the classes the slow way. It returns a dictionary from each set of ends, as a sorted tuple, to the list of the substrings that have it, the shortest first.
- `Automaton(text)` builds the graph in linear time. State 0 stands for the empty text, and each other state for one class. It has three lists with one entry for each state: `next`, a dictionary from a letter to the state that this letter leads to, `length`, the length of the longest substring in the class, and `link`, explained below. And it has three methods:
    - `count(word)`: how often the word occurs in the text, also overlapping.
    - `distinct()`: how many different substrings the text has.
    - `longest_common(other)`: the longest text that is a substring of both.

The *link* of a state leads to the state of the longest suffix that has more ends. Take the longest substring of the class and remove letters from the front until the set of ends grows: there you are. For the state 0 it is −1.

### Example

The five classes of a small text. Then a text of 10,000 letters.

```python
for ends, words in classes("abcbc").items():
    print(ends, words)
small = Automaton("abcbc")
print(small.distinct(), small.count("bc"), small.longest_common("xcbcb"))

rng = random.Random(0)
large = Automaton("".join(rng.choice("acgt") for _ in range(10_000)))
print(large.distinct(), "substrings,", len(large.length), "states")
print(large.count("gatt"), "times gatt")
```

```text output
(1,) ['a']
(2,) ['ab']
(3,) ['abc']
(4,) ['cb', 'bcb', 'abcb']
(5,) ['cbc', 'bcbc', 'abcbc']
(2, 4) ['b']
(3, 5) ['c', 'bc']
12 2 cbc
49946594 substrings, 16194 states
30 times gatt
```

### Rules

- `classes` gives the keys in the order in which their first word begins and then ends: go through the starts from left to right, and for each start through the ends. The empty text belongs to no class. For an empty text the result is `{}`.
- The states behind state 0 can have any numbers. A transition is there exactly if the word with the letter behind it is a substring.
- `word` has at least one letter. `count` takes as many steps as `word` has letters, or fewer, and does not look at the text.
- If several common substrings have the greatest length, `longest_common` returns the one that ends first in `other`. It is `""` if there is none. It takes one walk over `other`.
- The text can have 50,000 letters, so building the automaton must not take quadratic time.

### Hints

<details>
<summary>Hint 1: one more letter</summary>

Add the letters one by one. The whole text so far is always the longest word of some state, call it `last`. With a new letter, which words are new? All of them are suffixes of the new text. Follow the links from `last`: these states contain all suffixes of the old text.

</details>

<details>
<summary>Hint 2: when a class breaks apart</summary>

On the way along the links you meet a state `p` that already has a transition with the new letter, to a state `q`. If `length[q] == length[p] + 1`, all is well, and `q` is the link of the new state. If `q` is longer, some of its words end at the new place and some do not. Then the short ones need a state of their own: a copy of `q` with another length. Which transitions have to be bent to the copy?

</details>

<details>
<summary>Hint 3: counting the ends</summary>

Each state that was made for a new letter brings one end, and a copy brings none. All ends of a state are also ends of its link. In which order do you have to add them up?

</details>

## Theory

### The classes form a tree

Take two substrings $u$ and $v$ with $u$ not longer than $v$. If they have an end in common, $u$ is a suffix of $v$ there, and then it is one everywhere. So the ends of $v$ are a part of the ends of $u$. Two sets of ends are therefore either disjoint, or one contains the other. Sets like that form a tree, and `link` leads to the parent.

In a class, the words are suffixes of the longest one, with all lengths from some shortest one up. The one that is a letter shorter than the shortest belongs to the parent. So a class with the longest length $\ell$, whose link has the length $\ell'$, holds exactly $\ell - \ell'$ words, and the number of all substrings is the sum of these differences.

### Why there are so few

Each letter makes one state and at most one copy, so there are at most $2n$ of them. More exactly, it is $2n - 1$ for $n \ge 2$, and a text like `abbbb` reaches it. The number of transitions is at most $3n - 4$ for $n \ge 3$.

## Explanation

The loop that bends the transitions looks as if it could take long for each letter. It cannot, in total: each step of it makes the link of the last state shorter, and one letter makes it longer by one at most. That is the usual argument for amortized cost.

The step that people get wrong is the copy. It takes over the transitions and the link of `q`, it gets the length `length[p] + 1`, and then both `q` and the new state get the copy as their link. It must not count as an end, since no prefix of the text belongs to it.

`longest_common` shows what links are good for. Walk over the other text. If the next letter has no transition, go to the link: that is the longest suffix of the current match that can go on differently. The current length only falls when you follow links, so the walk is linear.

A suffix array answers the same questions with less memory, by binary search. The automaton is built letter by letter, so the text can still grow while you use it. A suffix tree is close to both: the links of the automaton for a text are the suffix tree of the reversed text.

## Afterwards

<details>
<summary>What does a state of a suffix automaton stand for?</summary>

A set of substrings that end at the same places in the text. They are suffixes of one another, with lengths without a gap.

</details>

<details>
<summary>How do you count the different substrings with it?</summary>

For each state, the length of its longest word minus the length of the longest word of its link. The sum over all states is the number.

</details>

<details>
<summary>How many states can it have for a text of n letters?</summary>

At most $2n - 1$ for $n \ge 2$. Each letter adds one state, and sometimes one copy.

</details>
