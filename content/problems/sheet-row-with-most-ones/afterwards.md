<details>
<summary>Each row has its zeros first and then its ones. Why does the column pointer never have to move back to the right?</summary>

It stands where the ones of the best row begin. A row matters only if it has a one to the left of that place, so nothing to the right can improve the result.

</details>

<details>
<summary>You could also run a binary search in every row. When is that better than the walk?</summary>

With few rows and many columns: about $r \log c$ reads against $r + c$. One row with 100,000 cells takes 17 reads instead of up to 100,000.

</details>

<details>
<summary>Two rows have the same number of ones, and the first should win. Where does the solution take care of it?</summary>

The best row changes only when the pointer has moved, which takes strictly more ones. To let the last one win, you would have to accept an equal count too.

</details>
