<details>
<summary>Which list of four values takes more passes of bubble sort, `[4, 1, 2, 3]` or `[2, 3, 4, 1]`?</summary>

The second: 4 passes against 2. A large value travels to the end in one pass, but a small one moves only one place to the left per pass.

</details>

<details>
<summary>How do you know the number of passes without sorting?</summary>

Count for each value how many larger ones stand before it. One of them passes it in each round, so the largest count, plus the last pass without a swap, is the answer.

</details>
