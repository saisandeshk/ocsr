<details>
<summary>Why is it not enough to compare each node with its two children? Give a tree.</summary>

The rule holds for the whole side. In `[5, 1, 6, None, None, 3, 7]` every child is on the right side of its parent, but the 3 is to the right of the 5.

</details>

<details>
<summary>What do you pass down instead?</summary>

The range that is allowed. On the way to the left the value of the node becomes the upper limit, on the way to the right the lower one.

</details>

<details>
<summary>How else can you check it, with an order you know?</summary>

Inorder has to give strictly increasing values, so comparing each with the one before it is enough.

</details>
