---
name: logic-board-with-a-hole
title: Cover a board with one hole (induction as a program)
tags: [logic, induction, recursion]
difficulty: Intermediate
---

## Statement

A board has $2^n \times 2^n$ squares, and one of them is missing. Your pieces have the shape of an L: three squares, a block of 2 by 2 without one of its corners. Can you cover the board exactly, wherever the hole is?

For $n = 1$ it is one piece. For $n = 10$ there are more than a million squares, and you will not find an answer by trying. But there is a proof by induction that it always works: it shows how to solve a board if you can solve boards of half the width. Such a proof is a program already. It needs somebody to write it down.

Write the function `cover(n, hole)`. `hole` is the square that is missing, a tuple `(row, column)` with both from 0 to $2^n - 1$. Return a list of pieces. Each piece is a list of three squares `(row, column)`.

### Example

A board of 4 by 4 with a hole in the first row, and how many pieces a board of 256 by 256 needs. There are several ways to cover a board, and yours may look different.

```python
board = [["#"] * 4 for _ in range(4)]
for name, piece in zip("abcde", cover(2, (0, 1))):
    for row, column in piece:
        board[row][column] = name
print("\n".join("".join(row) for row in board))
print(len(cover(8, (100, 200))), (4**8 - 1) // 3)
```

```text output
a#bb
aaeb
ceed
ccdd
21845 21845
```

### Rules

- Every square except the hole lies in exactly one piece, and the hole in none.
- Any solution is right. The order of the pieces and of the squares in a piece does not matter.
- A board with $n = 0$ is a single square, and that is the hole. The list is empty.
- `n` is at most 8 in the tests.

### Hints

<details>
<summary>Hint 1: the smaller boards</summary>

Cut the board in the middle, across and down. That gives four boards of half the width. One of them has a hole. What is wrong with the other three?

</details>

<details>
<summary>Hint 2: one piece at the right place</summary>

If each of the other three had a hole too, you could solve all four. You are free to put down the first piece wherever you like. Where does it make one hole in each of the three?

</details>

<details>
<summary>Hint 3: where a small board lies</summary>

The function calls itself for a part of the board, so it has to know where that part begins. An inner function with the arguments `top`, `left`, `size` and `hole` keeps all squares in the numbering of the whole board.

</details>

## Theory

### The proof

*Claim: for every $n \ge 0$, a board of $2^n \times 2^n$ with any one square missing can be covered.*

*Start.* For $n = 0$ nothing is left to cover.

*Step.* Suppose the claim is true for $n$. Take a board for $n + 1$ and cut it into four quarters of $2^n \times 2^n$. The hole lies in one of them. The four squares around the center belong to four different quarters. Put one piece on the three of them that are not in the quarter with the hole. Now each quarter has exactly one square that is missing or covered already. By the assumption, each can be covered. $\square$

The assumption is used four times, for four boards with different holes. This is why the claim has to say *any* square. If it said "with the upper left corner missing", the step would not work, though the claim would be weaker. In a proof by induction, a stronger claim can be the one that is easier to prove, because it also gives you more to work with.

### A by-product

Each piece covers three squares, so $4^n - 1$ is divisible by 3 for every $n$. The proof never talks about that, and has shown it.

## Explanation

The start of the induction is the case in which the function does not call itself. The assumption is the call for the smaller board: you use it without asking how it does it. Whoever tries to follow all calls at once gets lost, and whoever trusts the claim for the smaller board is done after one step.

There is one piece for each call that has something to do, so the time grows with the number of squares, and no program can be faster than its own output.

The four quarters are independent of each other. That is why such programs can use many processors. Fast matrix multiplication, merge sort and the fast Fourier transform have the same shape: divide, let the claim for the smaller size do the work, and put the parts together.

The proof is by Solomon Golomb, who also gave these shapes their name, *polyominoes*, in 1953.

## Afterwards

<details>
<summary>What are the two parts of a proof by induction, and what are they in a recursive function?</summary>

The start is the case that is answered directly. The step is the call for a smaller case, whose result is taken as correct.

</details>

<details>
<summary>How is a board of 2ⁿ⁺¹ by 2ⁿ⁺¹ with a hole reduced to four smaller ones?</summary>

One L-shaped piece is laid around the center so that it covers one square in each of the three quarters without the hole. Then every quarter has one square that is taken.

</details>

<details>
<summary>Why can it help to prove a stronger claim by induction?</summary>

The step may use the claim for the smaller case. If the claim says more, there is more to use.

</details>
