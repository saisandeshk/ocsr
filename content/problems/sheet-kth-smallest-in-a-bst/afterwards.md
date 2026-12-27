<details>
<summary>Why can the walk stop early, and how many nodes does it see?</summary>

Inorder begins with the smallest value, so it can end at the `k`-th. It sees the path down to the smallest and about `k` nodes from there.

</details>

<details>
<summary>The question is asked often, and the tree changes in between. What would you store?</summary>

The size of its subtree in every node. The size of the left side says which way the `k`-th value is, so each question follows one path down.

</details>
