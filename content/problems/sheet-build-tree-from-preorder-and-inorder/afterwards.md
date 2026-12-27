<details>
<summary>What do you learn from each of the two orders?</summary>

From the preorder the root, its first value. From the place of that value in the inorder, which values are on its left and which on its right.

</details>

<details>
<summary>What makes the difference between $n^2$ and `n` steps?</summary>

A dictionary with the place of every value, instead of a search through the inorder each time, and positions instead of copies of the lists.

</details>

<details>
<summary>Would preorder and postorder do as well?</summary>

No. When a node has one child, they do not tell on which side it is.

</details>
