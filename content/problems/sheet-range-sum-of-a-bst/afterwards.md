<details>
<summary>You add up all values between two limits in a search tree. When do you skip a whole side?</summary>

When the node is below the lower limit, its left side is smaller still, and when it is above the upper one, its right side is larger still. Only a node within the range has two sides to visit.

</details>

<details>
<summary>How many nodes does the walk see?</summary>

Those within the range and about two paths along its edges. In a balanced tree of 1023 values, a range of 11 values needs 20 visits.

</details>

<details>
<summary>Very many such questions are asked. What do you store in each node?</summary>

The sum of its subtree. Then a side that lies fully within the range is added at once, and a question follows only the two edges.

</details>
