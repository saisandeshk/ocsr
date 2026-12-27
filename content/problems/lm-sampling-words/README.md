---
name: lm-sampling-words
title: Let it write
tags: [language-models, sampling]
difficulty: Intermediate
---

## Statement

A language model writes by rolling dice. It looks at what it has, reads the probabilities of what could come next, draws one of the symbols by them, and starts again. For a [table of pairs](lm-bigram-counts) all it has to look at is the last symbol.

Write `sample_word(probs, itos, rng, max_len=50)`. `probs[i, j]` is the probability that symbol `j` comes after symbol `i`, and symbol 0 is the mark `.` for the beginning and the end. Start at the mark. Draw the next symbol by the row of the present one, add it to the word, and go on from there. When the mark is drawn, the word is done. It also ends when it has `max_len` letters. Return it as a string, without marks.

You get one source of chance, `rng`. For every draw, take one number $u$ with `rng.random()`, which lies between 0 and 1, and turn it into a symbol: put the probabilities of the row behind each other on a line from 0 to 1, and see in which one $u$ falls.

```text
row     0.2     0.5           0.3
      |-------|-------------|---------|
      0      0.2           0.7        1
u = 0.6 ............^          symbol 1
```

### Example

After the mark comes `a` for certain. After an `a`, the word ends in half of all cases.

```python
probs = np.array([[0.0, 1.0, 0.0], [0.5, 0.2, 0.3], [0.1, 0.9, 0.0]])
rng = np.random.default_rng(3)
print([sample_word(probs, [".", "a", "b"], rng) for _ in range(5)])
```

```text output
['a', 'aa', 'a', 'aba', 'a']
```

### Rules

- One call of `rng.random()` for each symbol that is drawn, the final mark included, and nothing else from `rng`. After `max_len` letters nothing more is drawn. So a seed always gives the same words.
- Symbol `j` belongs to the numbers from the sum of all probabilities before it up to, but not including, the sum with its own. A symbol with the probability 0 can never be drawn.
- The rows may add up to 0.9999999 through rounding. The function has to work all the same.

### Hints

<details>
<summary>Hint 1: the borders on the line</summary>

`np.cumsum` of a row gives the right end of each stretch. Which stretch does $u$ fall into, if you know how many of these ends are at most $u$?

</details>

<details>
<summary>Hint 2: a search that is there already</summary>

`np.searchsorted(ends, u, side=...)` counts them. `side` decides what happens when $u$ is exactly on a border. Try it with $u = 0$ and a first probability of 0.

</details>

<details>
<summary>Hint 3: a number behind the last end</summary>

If the ends stop at 0.9999999 and $u$ is larger, the count is $V$, and there is no symbol $V$. What do you do with that?

</details>

## Theory

### Why this draws with the right probabilities

$u$ is equally likely to be anywhere between 0 and 1. The chance that it falls into a stretch is the length of the stretch, and the length is the probability of the symbol. No matter how uneven the probabilities are, one ordinary random number is enough for each draw.

### Why not always take the most likely one?

Then the same word would come out every time, and usually a dull one. In a table of pairs it often runs in a circle: `a` most often leads to `n`, and `n` most often to `a`. Drawing by the probabilities gives each word as often as the model believes in it. Later methods lie in between and draw only from the most likely symbols.

## Explanation

With `side="right"`, a $u$ that lies on a border belongs to the stretch behind it. With `side="left"` it would belong to the one before, and $u = 0$ would select symbol 0 even if its probability is 0: a word of length 0 that the model holds for impossible.

`min(..., V - 1)` is for the last border. The probabilities come from a division and do not always add up to exactly 1. It happens once in many millions of draws, which makes it a mistake that shows up after days.

`rng.choice(V, p=row)` does the same and checks the row first. It takes about three times as long, which matters when a model has to write a million words.

## Afterwards

<details>
<summary>How do you draw from any list of probabilities with one random number between 0 and 1?</summary>

Add them up step by step, and take the first symbol at which the sum is above the number.

</details>

<details>
<summary>Why does a language model draw the next token instead of taking the most likely one?</summary>

The most likely one is the same every time. The text becomes dull and often repeats itself in a circle. Drawing gives each text as often as the model expects it.

</details>
