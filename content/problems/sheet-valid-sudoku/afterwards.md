<details>
<summary>Nine rows, nine columns and nine boxes must not hold a digit twice. How do you do with one set?</summary>

Put the kind of the group and its number into the key: `("row", r, digit)`, `("col", c, digit)`, `("box", b, digit)`. Tuples as keys save you 27 sets.

</details>

<details>
<summary>In which of the nine boxes does the cell `(r, c)` lie?</summary>

`(r // 3) * 3 + c // 3`. It is the formula for a cell in a list of rows, applied to a small grid of 3 by 3 boxes. Used as a key, the pair `(r // 3, c // 3)` does as well.

</details>
