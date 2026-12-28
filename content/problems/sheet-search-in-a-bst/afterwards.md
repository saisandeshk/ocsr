<details>
<summary>What does one comparison rule out in a search tree, and when does that save nothing?</summary>

A whole side. If the tree is a chain, that side is empty, and the search reads every node. The cost is the height, and $\log n$ only if the tree is balanced.

</details>

<details>
<summary>Why does the search need no recursion and no stack?</summary>

It never comes back. As soon as only one of the two sides is followed, a loop with one pointer is enough.

</details>
