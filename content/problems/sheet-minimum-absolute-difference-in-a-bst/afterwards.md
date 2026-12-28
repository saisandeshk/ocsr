<details>
<summary>Among `n` values you look for the two that are closest. Which pairs do you have to compare?</summary>

Only neighbors in sorted order. If another value lies between two, it is closer to each of them. For a search tree inorder gives this order for free.

</details>

<details>
<summary>Is the closest pair always a parent and its child? Give a tree.</summary>

No: in `[10, 5, 20, 1, 9]` it is 9 and 10, and the 9 hangs below the 5. So compare with the value visited before, not with the parent.

</details>

<details>
<summary>Why does `prev` begin with `None` and not with 0?</summary>

With 0 the first value would be compared with a number that is not in the tree, and a small first value would win.

</details>
