---
name: research-tot-select-top-b
title: Twenty-four with a tree of thoughts
tags: [reasoning, search, trees]
difficulty: Advanced
---

## Statement

Four numbers and the four operations have to give 24. From 4, 9, 10 and 13 one gets $(10 - 4) \cdot (13 - 9)$. A model that writes down a single line of reasoning mostly fails at this game: after one wrong first step, nothing can save it. With a *tree of thoughts*, it writes down several first steps, judges how promising each one looks, and goes on from the best.

A *state* is a tuple with an entry `(value, text)` for each number that is left. The value is a `Fraction`, so that nothing is lost by rounding, and the text says how it came about. The game begins with `((Fraction(4), "4"), (Fraction(9), "9"), …)`.

- `next_states(state)` returns a list with all states after one more step. A step takes two entries out and puts their result at the end. Go through the pairs of positions $(0, 1), (0, 2), \dots, (1, 2), \dots$ For the entries $a$ and $b$ of a pair, in this order, the results are $a + b$, $a - b$, $b - a$, $a \cdot b$, $a / b$ and $b / a$, without a division by 0. The text of a result is `(a + b)` with the texts of both, and `-`, `*`, `/` for the others.
- `tree_search(numbers, judge, width)` looks for 24. It goes down level by level, with one step on each: it makes all next states of all states that it has, and keeps the `width` most promising ones. `judge(values)` gets a tuple with the values of a state and returns a number, and higher is better. Once a single number is left, there is nothing to judge: return the text of the first state with the value 24, or `None`.

### Example

The judge takes a quick look only: how close are the plain sum and the plain product to 24? For all 126 games with numbers from 1 to 6, a wider search makes up for a judge that is often wrong.

```python
def judge(values):
    return -min(abs(sum(values) - 24), abs(prod(values) - 24))

games = list(combinations_with_replacement(range(1, 7), 4))
for width in (1, 5, 20, 1000):
    found = [tree_search(game, judge, width) for game in games]
    print(f"width {width:4}: {sum(text is not None for text in found)} solved")
print(tree_search((4, 9, 10, 13), judge, 20))
```

```text output
width    1: 70 solved
width    5: 85 solved
width   20: 100 solved
width 1000: 105 solved
((10 - 4) * (13 - 9))
```

### Rules

- `numbers` holds at least two whole numbers above 0.
- Of equally promising states, those that were made first are kept.
- `judge` stands for a call to a model, so it is asked once for each new state with at least two numbers, and never for a single number.

### Hints

<details>
<summary>Hint 1: what stays</summary>

For a pair of positions, the new state consists of all entries that are in neither of the two places, and the result. Tuples can be joined with `+`.

</details>

<details>
<summary>Hint 2: the best ones, without mixing up equals</summary>

`sorted` keeps the order of equal entries. With `key` you can sort by the judge, and it is asked once for each entry.

</details>

<details>
<summary>Hint 3: the last level is different</summary>

As long as the states have more than two numbers, make all next states and cut. When they have two, the next step leaves one number each. Then only look.

</details>

## Theory

### How large the tree is

Four numbers have 6 pairs with up to 6 results each: 36 states on the first level. Each of them has 18 next ones, and each of those 6. So the whole tree has $36 \cdot 18 \cdot 6 = 3888$ ends. A computer goes through them in milliseconds. A model that has to read and judge every state cannot. With a width of 5, it judges $36 + 5 \cdot 18 = 126$ states.

This is a *beam search*, with one difference to the one for [writing text](txf-lm-beam-search-decoding): the steps are whole thoughts and not single tokens, and the judge is asked instead of adding up probabilities.

### What the judge has to be good at

It does not need to know the way. It only needs to notice when a state is hopeless. That is often easier: a look at 1, 1 and 13 says that this will never be 24. In the study that introduced the method, a model solved 4 % of the games with one line of reasoning, 45 % with a width of 1, and 74 % with a width of 5.

## Explanation

`Fraction` matters here. The only solution for 3, 3, 8, 8 is $8 / (3 - 8/3)$. With floats, it gives 23.999999999999989, and a test for equality fails.

The search cannot go back. If the right state is cut on the first level, all that follows is for nothing, however good the judge is later. A wider beam helps, and so does a search that remembers what it has left out and returns to it, such as Monte Carlo tree search.

Many states are the same in another order, such as those from $1 + 2$ and then $+\,3$, and from $2 + 3$ and then $+\,1$. They take up places in the beam. A set of the sorted values that were seen would throw them out.

For most tasks, checking all of this costs more than it brings. Asking a model [many times and counting](research-sc-majority-vote) is cheaper. A tree is worth it where one wrong step ruins everything, and where a state can be judged before the end.

## Afterwards

<details>
<summary>What does a tree of thoughts need beside a model that proposes steps?</summary>

Something that judges an unfinished state: how promising is it? Without that, one cannot choose where to go on.

</details>

<details>
<summary>A beam search has thrown out the state that leads to the solution. Can it still find it?</summary>

No. It never goes back. A wider beam makes this less likely.

</details>
