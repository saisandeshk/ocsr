---
name: research-megatron-tp-matmul
title: A product on a grid of cards
tags: [distributed, linear-algebra]
difficulty: Advanced
---

## Statement

Two matrices are so large that no card can hold even one of them. Cutting one of them into [columns](research-megatron-column-shard) or [rows](research-megatron-row-allreduce) does not help, because every card would still need the other one as a whole. So both are cut into tiles. With $P = q^2$ cards in a square of $q$ rows and $q$ columns, the card $(i, j)$ holds the tile $A_{ij}$ and the tile $B_{ij}$, and at the end it should hold the tile $C_{ij}$ of the product:

$$C_{ij} = \sum_{k=0}^{q-1} A_{ik}\, B_{kj}$$

The card has almost none of the tiles that it needs for this. They come in $q$ rounds. In round $k$, the cards of column $k$ send their tile of $A$ to everybody in their *row*, and the cards of row $k$ send their tile of $B$ to everybody in their *column*. Then every card multiplies the two tiles that have arrived, adds the result to its own tile of $C$, and forgets them. This method is called SUMMA.

A grid is a list of $q$ lists with $q$ arrays each.

- `tiles(M, q)` cuts a matrix into such a grid. Both sides of $M$ can be divided by $q$.
- `whole(grid)` puts it together again.
- `grid_product(A, B)` takes two grids and returns the grid of the product, computed in the rounds above. `send_row(A, k)` and `send_column(B, k)` are the only ways to get a tile from another card. They are there for you: each returns a grid with what every card has received.
- `received(m, n, p, q)` returns how many numbers each card receives in all rounds together, for $A$ $(m, n)$ and $B$ $(n, p)$. What a card sends to itself does not count, so take the card that has to receive $q - 1$ tiles of each.

### Example

```python
rng = np.random.default_rng(0)
A, B = rng.normal(size=(6, 4)), rng.normal(size=(4, 8))
C = grid_product(tiles(A, 2), tiles(B, 2))
print(np.allclose(whole(C), A @ B), C[0][1].shape)
n = 100_000
for q in (2, 8, 32):
    print(f"{q * q:5} cards: {received(n, n, n, q) * 4 / 1e9:5.1f} GB each")
```

```text output
True (3, 4)
    4 cards:  20.0 GB each
   64 cards:   8.8 GB each
 1024 cards:   2.4 GB each
```

### Rules

- In every round, a card uses only its own tile of $C$ and the two that have arrived.
- `whole` works for grids with any number of rows and columns, also for tiles of different sizes that fit together.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: cut twice</summary>

`np.split(M, q)` cuts into rows of tiles. Each of these is cut once more, along the other axis.

</details>

<details>
<summary>Hint 2: what arrives in a round</summary>

After `send_row(A, k)`, the card $(i, j)$ has the tile $A_{ik}$. After `send_column(B, k)`, it has $B_{kj}$. Compare that with the sum for $C_{ij}$.

</details>

## Theory

### What a card has to receive

Every card receives about $\frac{mn}{q}$ numbers of $A$ and $\frac{np}{q}$ of $B$. So with four times as many cards, $q$ doubles and each card receives half as much. Cutting only one of the matrices would mean that every card receives the *whole* other one, whatever the number of cards.

It can be proved that no method with this little memory gets by with much less. If a card can keep several copies of the tiles, there are methods with fewer messages still.

### Why the rounds need no order

Matrix multiplication is a sum over $k$, and the order of a sum does not matter. So a card can begin the next round while the last tiles are still on their way.

## Explanation

Memory stays small: at any time, a card holds its three tiles and the two that have arrived. For the largest matrices in science, this is what makes the product possible at all.

Language models rarely need it. Their matrices fit onto a card a few times over, and the time that counts is the *latency* of many small messages. So Megatron cuts only one matrix of each product and has a single exchange for each block. In a grid, there would be two in every round. On chips that are wired as a grid, such as Google's, two dimensions pay off.

A grid that is not square works as well, with as many rounds as there are columns of tiles in $A$.

## Afterwards

<details>
<summary>What is gained by cutting both matrices of a product into tiles?</summary>

No card ever holds a whole matrix, and what each has to receive falls with the root of the number of cards. If only one is cut, every card needs the other one completely.

</details>

<details>
<summary>What travels in round k of a product on a grid of cards?</summary>

The tiles of column k of A along the rows, and those of row k of B along the columns. Every card multiplies the two that arrive and adds them to its tile of the result.

</details>
