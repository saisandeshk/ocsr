<details>
<summary>What takes the place of the node, in each case?</summary>

When one side is empty, the other side, and that covers a leaf too. When both are there, the smallest value of the right side, which is then deleted from there.

</details>

<details>
<summary>Why does that value fit?</summary>

It is larger than everything on the left and smaller than everything else on the right. The largest value of the left side would fit as well.

</details>

<details>
<summary>Why does the function return a node?</summary>

The parent has to learn what stands there now: `root.left = delete_node(root.left, key)`. That needs no pointer to the parent, and works when the root itself goes.

</details>
