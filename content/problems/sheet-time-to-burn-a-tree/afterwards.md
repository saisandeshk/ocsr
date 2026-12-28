<details>
<summary>A fire spreads from one node of a tree to its neighbors, one step at a time. Which distance is the answer?</summary>

The distance to the farthest node. The rounds of a search from the start count it, less the round in which only the start burns.

</details>

<details>
<summary>You may choose where the fire starts. How long does it take in the worst and in the best case?</summary>

In the worst case as many steps as the longest path in the tree has edges, from one of its ends. In the best case half of that, rounded up, from its middle.

</details>

<details>
<summary>Several nodes burn at the beginning. What changes in the search?</summary>

Only the start: all of them go into the queue at distance 0. Each node is then reached from the nearest fire.

</details>
