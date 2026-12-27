<details>
<summary>Where does the cell `(i, j)` go when a matrix with `m` rows turns clockwise? How do you check such a formula?</summary>

To `(j, m - 1 - i)`. Check two corners: `(0, 0)` has to go to the top right, and `(m - 1, 0)` to the top left.

</details>

<details>
<summary>Which two simple steps turn a square matrix clockwise in place?</summary>

Flip it upside down, then mirror it at the main diagonal. That is what `zip(*matrix[::-1])` does. In the other order it turns counterclockwise.

</details>
