<details>
<summary>You take `k` cards from the two ends of a row. Which part of the row is easier to describe?</summary>

What stays: one run of `n - k` neighbors. The most points for you means the smallest sum for that run, which is a window of fixed length.

</details>

<details>
<summary>Why not take the larger of the two end cards each time? Give an example.</summary>

`[1, 100, 2, 3]` with `k = 2`: that takes 3 and 2, which makes 5. Taking 1 first opens the way to 100 and makes 101.

</details>

<details>
<summary>Which other tasks turn around when you look at what is left?</summary>

Taking from both ends until a sum `x` is reached with the fewest values: the rest is the longest run with the sum `total - x`. "From either end" is the sign for it.

</details>
