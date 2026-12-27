<details>
<summary>What does union-find tell you about an edge?</summary>

Whether its two ends are connected already. The edge for which that is true closes the cycle, and because the edges are read in order, it is the last one of the cycle in the list.

</details>

<details>
<summary>Which two habits keep the trees in union-find flat?</summary>

The smaller tree is hung under the larger one, and every search shortens the way for the next one. Together they make the cost of a step nearly constant.

</details>
