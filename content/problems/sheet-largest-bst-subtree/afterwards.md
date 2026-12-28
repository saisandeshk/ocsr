<details>
<summary>You look for the largest part of a tree that is a search tree. What does each node have to learn from its two sides?</summary>

Whether they are search trees, how many nodes they have, and their smallest and largest value. From these it can answer the same questions for itself.

</details>

<details>
<summary>Why does an empty side report plus infinity as its smallest value and minus infinity as its largest?</summary>

Then `left_high < node.val < right_low` holds by itself, and `min` and `max` ignore the two. The right value for "nothing" saves a case.

</details>

<details>
<summary>Checking every node with a separate test for search trees is also right. What does it cost, and for which tree?</summary>

The test reads the whole part below each node, about $n^2 / 2$ steps for a chain. Asking the children first reads each node once.

</details>
