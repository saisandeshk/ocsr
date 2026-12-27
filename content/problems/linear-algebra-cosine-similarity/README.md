---
name: linear-algebra-cosine-similarity
title: Direction counts, length does not
tags: [math, linear-algebra, search]
difficulty: Beginner
---

## Statement

Describe each text by how often it uses each word of a list. Two texts about the same thing use the same words, so their vectors point the same way. The dot product rewards that. It also rewards length: a book mentions everything somewhere, and has a large dot product with every question. The *cosine similarity* divides the lengths out, and only the direction is left:

$$\cos(q, r) = \frac{q \cdot r}{\lVert q \rVert\, \lVert r \rVert}$$

It is 1 for the same direction, 0 for a right angle, and $-1$ for the opposite direction.

Write two functions.

`cosine_to_all(query, rows)` compares one vector of shape $(D,)$ with every row of an array $(N, D)$ and returns the similarities, $(N,)$.

`most_similar(query, rows, k)` returns the indexes of the `k` rows that are most similar, the best one first, as an array.

### Example

Counts of the words "piano", "keys" and "door". The question is about pianos. The dot product picks the last text, a long one about everything. The cosine picks the first one.

```python
query = np.array([2.0, 1.0, 0.0])
texts = np.array([[4.0, 2.0, 0.0], [0.0, 1.0, 3.0], [9.0, 30.0, 40.0]])
print(texts @ query)
print(cosine_to_all(query, texts).round(3))
print(most_similar(query, texts, 2))
```

```text output
[10.  1. 48.]
[1.    0.141 0.423]
[0 2]
```

### Rules

- A vector of zeros has no direction. Its similarity to everything is 0, and no `nan` and no warning comes up.
- No result lies outside of $-1$ to 1, not even by a rounding error.
- Among rows that are equally similar, the one with the lower index comes first. The tests take only exact ties.
- `k` is between 1 and $N$. Use no loop over the rows. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all dot products in one step</summary>

`rows @ query` has the shape $(N,)$. Which other $N$ numbers do you need, and along which axis do you add up to get them?

</details>

<details>
<summary>Hint 2: zeros below the line</summary>

For a row of zeros, the dot product is 0 as well. By which number could you divide in place of 0 so that the result is what the rules ask for?

</details>

<details>
<summary>Hint 3: sorting downwards</summary>

`np.argsort` sorts upwards. What happens to the order if you sort the negative similarities? And with which `kind` do equal ones keep their order?

</details>

## Theory

### Where the cosine comes from

In a triangle with the sides $q$, $r$ and $q - r$, the law of cosines says $\lVert q - r \rVert^2 = \lVert q \rVert^2 + \lVert r \rVert^2 - 2 \lVert q \rVert \lVert r \rVert \cos\theta$. Multiplying out the left side gives $\lVert q \rVert^2 - 2\, q \cdot r + \lVert r \rVert^2$. What is left on both sides is

$$q \cdot r = \lVert q \rVert\, \lVert r \rVert \cos\theta$$

So the quotient above is the cosine of the angle between the two. In more than three dimensions, nobody has seen an angle, and this formula is its definition.

### Why it never leaves the range

Dividing each vector by its length gives two of length 1, and the similarity is their dot product. For these, $0 \le \lVert \hat q - \hat r \rVert^2 = 2 - 2\, \hat q \cdot \hat r$, so it is at most 1. With a plus in place of the minus, it is at least $-1$.

## Explanation

The product of the lengths is replaced by 1 where it is 0. The dot product is 0 there, so the quotient is right.

`np.clip` looks superfluous after the proof above, but with floats the similarity of a vector to itself is often `1.0000000000000002`. Whoever then asks `np.arccos` for the angle gets `nan`.

If the same rows are searched again and again, one divides each of them by its length once and stores the result. From then on a search is a single matrix product. That is what a vector database does when it is told to use cosine similarity.

A cosine near 0 does not mean the same everywhere. In many dimensions, two random vectors are nearly at a right angle. In a space of 1,000 dimensions, their cosine is mostly between $-0.06$ and $0.06$, so a value of 0.3 is far from chance there. In two dimensions it says nothing.

## Afterwards

<details>
<summary>What does the cosine similarity ignore that the dot product does not?</summary>

The lengths of the vectors. Only the angle between them counts.

</details>

<details>
<summary>When may you use the plain dot product in place of the cosine?</summary>

When all vectors have length 1. Then both are the same.

</details>

<details>
<summary>Why do programs clip a cosine to the range from -1 to 1?</summary>

Rounding can push it a hair outside, and the angle, `arccos`, is then `nan`.

</details>
