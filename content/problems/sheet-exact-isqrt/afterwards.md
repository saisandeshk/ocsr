<details>
<summary>Why does `int(n ** 0.5)` go wrong for large `n`?</summary>

`n ** 0.5` is a float with about 16 correct digits, and close below a square it is rounded up to the root of that square. For `n = 10**16 - 1` it gives 100,000,000, and the right answer is 99,999,999.

</details>

<details>
<summary>How do you find the root with whole numbers alone?</summary>

Search for the last `r` with `r * r <= n`. The test is true up to the answer and false after it, which is all that binary search needs. For 200 digits that is about 330 rounds.

</details>
