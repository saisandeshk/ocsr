<details>
<summary>A path must go from the root to a leaf. Why does a check at the empty tree, "is the rest 0", go wrong?</summary>

It also accepts a path that ends at a node with one child. For the root 1 with the child 2 and the target 1 it says yes. Check at the leaf itself.

</details>

<details>
<summary>The sum so far is already above the target. Why may you not give up?</summary>

Values further down can be negative. Cutting off a branch needs a promise about what is still to come.

</details>

<details>
<summary>The path may begin and end anywhere, as long as it goes downward. How do you count those with a given sum?</summary>

With prefix sums along the current path and a dictionary of their counts, as in a list. When you leave a node, take its prefix out again, or it counts for the branch beside it.

</details>
