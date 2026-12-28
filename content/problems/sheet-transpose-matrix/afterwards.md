<details>
<summary>How do you transpose a square matrix in place, and which mistake leaves it unchanged?</summary>

Swap the cells `(i, j)` and `(j, i)` for `j > i` only. A loop over all `j` swaps each pair twice, and everything is back where it was.

</details>

<details>
<summary>You prepare the result with `[[0] * rows] * cols` and fill it. What goes wrong?</summary>

There is only one row, which the outer list names `cols` times. A value written into one row appears in all of them. Write `[[0] * rows for _ in range(cols)]`.

</details>

<details>
<summary>Why does `zip(*matrix)` give the columns?</summary>

The star passes each row as an argument of its own, and `zip` takes the first value of all rows, then the second of all, and so on. It ends with the shortest row, so rows of different lengths lose values without a word.

</details>
