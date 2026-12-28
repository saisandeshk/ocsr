<details>
<summary>Two values of a sorted list were swapped. How many times does the list go down now?</summary>

Twice, or once when the two were neighbors: `1 5 3 4 2` and `1 3 2 4 5`. In a search tree you see the same during an inorder walk.

</details>

<details>
<summary>Which two values have to be swapped back?</summary>

The larger one of the first drop and the smaller one of the last drop. So the first is noted once, and the second is overwritten at each drop. With a single drop both come from it.

</details>
