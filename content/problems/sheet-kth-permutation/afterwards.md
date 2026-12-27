<details>
<summary>How do you find the first number without listing anything?</summary>

Each first number leads $(n - 1)!$ orderings. Dividing `k - 1` by that says which of the numbers it is, and the remainder goes on with the ones that are left.

</details>

<details>
<summary>Why `k - 1` and not `k`?</summary>

The blocks are numbered from 0. With `k` itself, the last ordering of each block would fall into the next one.

</details>
