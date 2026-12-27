<details>
<summary>The search remembers the number of the edge it came by. Why is the node it came from not enough?</summary>

Going back along the same edge is no cycle, but a second edge between the same two nodes makes one. Only the number tells them apart.

</details>

<details>
<summary>How do you find out without a search?</summary>

With union-find: an edge whose ends are already connected closes a cycle. Or by counting: `n` nodes in `c` parts have no cycle exactly when there are `n - c` edges.

</details>
