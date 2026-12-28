<details>
<summary>A node is below the lower limit. Which part of its subtree may still be kept?</summary>

Only something from its right side, which holds the larger values. The left side is smaller still and goes unseen. The trimmed right side takes the place of the node.

</details>

<details>
<summary>Why do you not return `root.right` at once when a node is too small?</summary>

The right child may be too small as well, or have parts that do not fit. It has to be trimmed first, and what comes back takes the place.

</details>
