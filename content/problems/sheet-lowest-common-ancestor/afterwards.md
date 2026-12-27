<details>
<summary>What does the function return for any part of the tree?</summary>

`p` or `q` if one of them is in it, their common ancestor if both are, and `None` if neither is. The first node that gets something from both sides is the answer.

</details>

<details>
<summary>Why may it stop at `p` without looking for `q` below it?</summary>

If `q` is below, `p` is the answer itself. If not, another branch finds `q`. That relies on both being in the tree.

</details>
