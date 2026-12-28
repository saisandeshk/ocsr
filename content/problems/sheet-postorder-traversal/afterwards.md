<details>
<summary>How do you get left, right, node with the loop that you know from preorder?</summary>

Let it visit node, right, left, and reverse the result. The reverse of "parent first" is "children first".

</details>

<details>
<summary>You have a list in which every parent stands before its children. How do you compute all heights without recursion?</summary>

Go through the list from the end. When a node is reached, both children are done. This also saves a deep chain from the limit on nested calls.

</details>
