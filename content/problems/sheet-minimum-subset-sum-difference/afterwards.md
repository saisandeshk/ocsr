<details>
<summary>You split numbers into two groups with sums as equal as possible. Why do you look only at one group?</summary>

If it has the sum `s`, the other one has `total - s`, and the difference is `total - 2 * s`. So you want the reachable sum that is closest to half from below.

</details>

<details>
<summary>There are only 40 numbers, but each may be a billion. What do you do instead of a table over the sums?</summary>

Cut the numbers into two halves of 20, list the million sums of each, sort one list, and search in it the best partner for each sum of the other. Few numbers or small numbers: ask which of the two you have.

</details>
