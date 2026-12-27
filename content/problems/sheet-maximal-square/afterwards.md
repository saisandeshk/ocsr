<details>
<summary>What does a cell of the table hold, and why is it one more than the smallest of three neighbors?</summary>

The side of the largest square of ones that has this cell in its lower right corner. A square of side `s` there needs squares of side `s - 1` that end above, to the left and diagonally, so the smallest of the three is the limit.

</details>

<details>
<summary>Would the same table find the largest rectangle?</summary>

No. A rectangle has two sides that can differ, and one number per cell cannot describe all that end there. That one is solved row by row, with the stack for a histogram.

</details>
