---
name: complex-paper-dragon
title: The dragon in a strip of paper (multiplying by i is a quarter turn)
tags: [complex numbers, geometry, recursion]
difficulty: Intermediate
---

## Statement

Take a long strip of paper and fold it in the middle, right half over left half. Do it again, always in the same direction. Then open the strip so that each fold becomes a right angle, and look at it from the side. A few folds give a crooked line, and many give a dragon. Nothing is needed to draw it but the number $i$: multiplying by $i$ turns an arrow by a quarter turn to the left, and multiplying by $-i$ turns it to the right.

![The strip after 3, 6 and 12 folds](plot.svg)

Write three functions.

- `turns(n)` returns the folds after folding `n` times, from the beginning of the strip to its end, as a string of `"L"` (turn left) and `"R"` (turn right). The first fold is an `"L"`, and later it stands in the middle.
- `path(n)` returns the corners of the line as a list of complex numbers. It starts in 0, the first step is 1, and every step has the length 1.
- `end(n)` returns the last point of the line, as two whole numbers `(x, y)`, without walking along the line.

### Example

Two folds give the turns `LLR`. The line ends in $2i$.

```python
for n in range(1, 5):
    print(turns(n), end(n))
print(path(2))
print(end(100))
```

```text output
L (1, 1)
LLR (0, 2)
LLRLLRR (-2, 2)
LLRLLRRLLLRRLRR (-4, 0)
[0, 1, (1+1j), 1j, 2j]
(-1125899906842624, 0)
```

### Rules

- `turns(0)` is the empty string, and the line is then a single step from 0 to 1.
- `turns` and `path` are called with $n \le 16$. The numbers in `path` may be `int` or `complex`.
- `end` is called with $n$ up to 1000. Its two numbers are exact, of the type `int`.

### Hints

<details>
<summary>Hint 1: the second half of the strip</summary>

Compare the two halves of the strip after the first fold. They lie on top of each other when the later folds are made, one of them upside down. So if you walk along the second half from its end to the middle, what do you see in place of an `L`?

</details>

<details>
<summary>Hint 2: an arrow that turns</summary>

Keep the current point and the current step, both as complex numbers. A letter changes the step, and the step changes the point.

</details>

<details>
<summary>Hint 3: the end without the way</summary>

Print the first few ends, and divide each one by the one before.

</details>

## Theory

### How the folds follow from each other

The first fold makes two layers. All later folds go through both. Walk along the first half from the beginning, and somebody else walks along the second half from the end: both come to the same folds at the same time, since they walk on top of each other. But for the other walker, the paper lies upside down. After opening, each fold that is a left turn for you is a right turn for you when you come to it later in the second half, because it is then passed in the opposite direction and from the other side of the crease. So

$$T_n = T_{n-1}\; L\; \overline{T_{n-1}}$$

where the bar means: read from the end, with $L$ and $R$ exchanged. This gives $L$, $LLR$, $LLRLLRR$, and so on.

### Where the line ends

In other words, the second half of the line is the first half, turned by a right angle around the middle point $E$, and walked in the other direction. The first half goes from 0 to $E$. So the end is where the point 0 goes when it is turned around $E$. Seen from $E$, the start is the arrow $-E$. Turned by $-i$, it is $iE$, and the end is

$$E + iE = (1 + i)\, E$$

Every fold multiplies the end by $1 + i$, that is, it turns it by 45° and makes it longer by the factor $\sqrt 2$. Since a strip without a fold ends in 1, after $n$ folds the end is $(1 + i)^n$. After 8 folds it is back on the axis, at $(1+i)^8 = 16$.

## Explanation

`path` never uses a sine or a cosine. The step is always one of $1, i, -1, -i$, and the points stay whole numbers.

Python's `complex` consists of two floats, so $(1 + i)^{1000}$ would be too large for exact results. `end` computes with two `int`s: $(1 + i)(x + iy) = (x - y) + i(x + y)$.

The dragon never uses an edge twice, although it touches its own corners. Four of them, each turned by a right angle, fill the whole plane without a gap. Chandler Davis and Donald Knuth wrote about it in 1970. John Heighway, a physicist, had found it by folding paper.

The turns can also be found without recursion: write the number $k$ of the fold as $2^a \cdot b$ with $b$ odd. It is an $L$ if $b$ leaves the remainder 1 when divided by 4.

## Afterwards

<details>
<summary>What does multiplying by i do to an arrow in the plane?</summary>

It turns it by a quarter turn to the left. The length stays the same.

</details>

<details>
<summary>What does multiplying by 1 + i do?</summary>

It turns by 45° and makes the arrow longer by the factor √2.

</details>

<details>
<summary>How do you find the turns after one more fold?</summary>

Write down the turns so far, then an L, then the turns so far from the end to the beginning with L and R exchanged.

</details>
