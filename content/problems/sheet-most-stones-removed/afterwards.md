<details>
<summary>A stone may go if another one is in its row or column. How many of a connected group can go?</summary>

All but one. Search through the group from one stone and remove the stones in the reverse order: each still has the one from which it was found. So the answer is stones less groups.

</details>

<details>
<summary>How do you join the stones without comparing all pairs?</summary>

Let each stone join its row with its column. Rows and columns are the nodes, stones are the edges, and each stone costs one step. Give the columns numbers of their own, or row 3 and column 3 become one node.

</details>
