<details>
<summary>Position `p` in the one long list: which row and which column is it?</summary>

`divmod(p, cols)`: row `p // cols`, column `p % cols`. Both use the number of columns. Using the number of rows works only for a square matrix, so test one that is not square.

</details>

<details>
<summary>Would it be faster to search for the row first and then within the row?</summary>

No, the two take the same number of steps, since $\log(mn) = \log m + \log n$.

</details>
