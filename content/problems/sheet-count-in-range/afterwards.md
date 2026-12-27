<details>
<summary>How many values of a sorted list lie in `lo..hi`, both ends included, with `bisect_left` and `bisect_right`?</summary>

`bisect_right(a, hi) - bisect_left(a, lo)`: the values up to and including `hi`, less the values below `lo`. Both functions count how many values stand before a place, so the difference is a count and needs no `+ 1`.

</details>

<details>
<summary>You have an unsorted list and one question about it. Is it worth sorting first?</summary>

No. One pass counts in `n` steps, and sorting takes $n \log n$. Sorting pays when there are many questions, since each one then costs only about $2 \log n$.

</details>
