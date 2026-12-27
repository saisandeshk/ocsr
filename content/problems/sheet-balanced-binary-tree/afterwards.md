<details>
<summary>Calling a function for the height at every node gives the right answer. What does it cost?</summary>

Each side is measured again for every node above it: about $n \log n$ steps for a balanced tree. One function that returns the height, or -1 for "not balanced", measures everything once.

</details>

<details>
<summary>Which tree fools a check that looks only at the root?</summary>

A root with two chains of three nodes. Both sides are equally high, and neither is balanced.

</details>
