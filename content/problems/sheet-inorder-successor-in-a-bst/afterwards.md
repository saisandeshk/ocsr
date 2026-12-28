<details>
<summary>You look for the smallest value above `p` in a search tree. Which search in a sorted list is that?</summary>

The upper bound. A node above `p` may be the answer, so note it and look further left. A node that is not above it can only lead you to the right.

</details>

<details>
<summary>Where does the successor of a node lie, seen from the node itself?</summary>

If it has a right side, at the leftmost place there. Otherwise further up, at the last ancestor from which the path went to the left. The walk from the root covers both cases without telling them apart.

</details>
