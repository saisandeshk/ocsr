<details>
<summary>Two trees give the same list in preorder. Are they the same? Give a pair.</summary>

Not always: a root 1 with a 2 on the left, and one with a 2 on the right, both give 1, 2. A list with a mark for every empty place is enough to rebuild the tree.

</details>

<details>
<summary>Two trees are compared node by node. In which order do you test for `None`?</summary>

First "both are empty", which is a success, then "one is empty", which is a failure. Only after that may you read `val`.

</details>

<details>
<summary>How do you find out whether a tree appears as a whole somewhere within another one?</summary>

Ask this question at every node of the large tree. That may take $m \cdot n$ steps. With both written as lists that mark empty places, it becomes a search for a piece of a list.

</details>
