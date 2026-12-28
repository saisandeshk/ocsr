<details>
<summary>You search among values and not among places: the smallest `x` with at least `k` cells `<= x`. Why is `x` always a value of the matrix?</summary>

The count changes only at values that stand in it. The first `x` at which it reaches `k` is one of these.

</details>

<details>
<summary>Rows and columns are sorted. How do you count the cells `<= x` without looking at all of them?</summary>

Begin at the end of the first row and go left while the cell is too large, then one row down. The pointer never goes back to the right, so it takes rows plus columns steps.

</details>

<details>
<summary>When is a heap that merges the rows the better way to the `k`-th value?</summary>

When `k` is small: it takes `k` steps of $\log r$ and reads only a corner. The search among values costs the same for every `k`.

</details>
