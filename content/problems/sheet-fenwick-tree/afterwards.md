<details>
<summary>What does `tree[i]` hold?</summary>

The sum of the last `i & -i` values up to place `i`, counted from 1. A prefix is put together from at most $\log n$ such pieces, one for each 1 in the binary form of `i`.

</details>

<details>
<summary>When is it better than a list of prefix sums?</summary>

When values change between the questions. There a change costs up to `n` steps and a question one; here both take $\log n$.

</details>

<details>
<summary>Can it answer questions about the minimum of a range?</summary>

Not in the same way. The sum of a range is one prefix less another, and a minimum cannot be taken away again. That is what a segment tree is for.

</details>
