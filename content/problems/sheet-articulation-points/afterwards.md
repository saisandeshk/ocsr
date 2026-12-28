<details>
<summary>In a depth-first search, why does the root need a rule of its own when you look for cut vertices?</summary>

Nothing lies above it, so the test for a way around it has no meaning. It is one exactly when it has two or more children in the search tree: between these there is no edge.

</details>

<details>
<summary>Can a graph have a cut vertex but no bridge?</summary>

Yes: two triangles that share one node. Losing any single edge breaks nothing, losing the shared node separates them. So the two questions need two tests.

</details>

<details>
<summary>For bridges you must not walk back along the edge you came by. Why does that not matter for cut vertices?</summary>

Seeing the parent lowers `low` at most to the number of the parent, and the test is `low[child] >= disc[parent]`. A way back to the parent itself does not save the graph when the parent goes.

</details>
