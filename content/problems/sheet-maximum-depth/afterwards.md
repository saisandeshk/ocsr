<details>
<summary>In which order do you think up a function on a tree?</summary>

First the empty tree. Then assume that the answers for the two sides are there, and combine them: here 0, and `1 + max(left, right)`.

</details>

<details>
<summary>For which trees does the recursion fail in Python?</summary>

For a tree that is one long chain, at a depth of about 1,000. A loop with a queue that counts the levels has no such limit.

</details>
