<details>
<summary>On the way down in a search tree you note the last smaller and the last larger value. Why are these the closest ones?</summary>

Each step narrows the range in which `x` lies, and the noted values are its two ends. When the walk falls off the tree, nothing in the tree lies between them.

</details>

<details>
<summary>In a sorted list the two neighbors of `x` stand side by side. And in the tree?</summary>

One may be far above the other: for 7 in `[8, 4, 12, 2, 6]` they are the root and a leaf. That is why you note them on the way and do not look around at the end.

</details>
