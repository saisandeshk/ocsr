<details>
<summary>You look at a tree from the right. Why is it not enough to go from right child to right child?</summary>

Where the right side ends early, a deeper node on the left becomes visible: in `[1, 2, 3, 4]` you see 1, 3, 4. Each level has its own last node.

</details>

<details>
<summary>How do you get the same view with recursion, without keeping levels?</summary>

Visit the right child first and hand down the depth. The first node that reaches a new depth is the one you see: `if depth == len(out)`.

</details>
