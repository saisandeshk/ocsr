<details>
<summary>You look for the nodes of a tree from which the farthest node is as near as possible. Why may you remove all leaves at once, again and again?</summary>

A leaf is no better than its neighbor as long as more than two nodes are left. Without the leaves every height falls by 1, so the best nodes stay the best.

</details>

<details>
<summary>Why are one or two nodes left at the end, never three?</summary>

They are the middle of the longest path. A path with an odd number of nodes has one middle, one with an even number has two.

</details>

<details>
<summary>How do you find the same nodes with two searches?</summary>

Go from any node to the farthest one, and from there to the farthest again. That is a longest path, and its middle is the answer.

</details>
