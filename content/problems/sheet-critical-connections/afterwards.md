<details>
<summary>What do `disc` and `low` say about a node?</summary>

`disc` is its number in the order of discovery. `low` is the smallest number that its part of the search tree can reach over an edge that is not in the tree.

</details>

<details>
<summary>When is the edge from a parent to a child a bridge?</summary>

When `low[child] > disc[parent]`. Nothing at or below the child leads back to the parent or above it, so this edge is the only way.

</details>

<details>
<summary>You look for single nodes whose loss cuts the network. What changes?</summary>

The test becomes `low[child] >= disc[parent]`, because a way back to the parent does not help when the parent is gone. The root counts only when it has two or more children in the search tree.

</details>
