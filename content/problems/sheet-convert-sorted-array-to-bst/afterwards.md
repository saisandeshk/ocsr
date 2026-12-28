<details>
<summary>Why does taking the middle value as the root make a balanced tree?</summary>

The two halves differ by at most one value, and the same holds in every part below. So the height is that of $\log n$ halvings.

</details>

<details>
<summary>Why does the function get two indices and not a slice of the list?</summary>

Each slice copies its values, and all levels together make $n \log n$ copies. Indices only name the part.

</details>

<details>
<summary>The sorted values are in a linked list, without access to the middle. How do you build the tree in one pass?</summary>

In inorder: build the left half by its size, take the next node of the list as the root, then build the right half. The list is read from front to back exactly once.

</details>
