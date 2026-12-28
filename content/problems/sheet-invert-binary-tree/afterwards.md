<details>
<summary>You invert a tree with `root.left = invert(root.right)` and then `root.right = invert(root.left)`. What comes out?</summary>

The old left side is lost: the second line reads the new left side and inverts it back. `[1, 2, 3]` becomes `[1, 3, 3]`. Assign both in one line, or keep one of them in a variable.

</details>

<details>
<summary>You may swap the children before or after you visit them. Why not in between?</summary>

In between, the right side is the one that was on the left and was already done. It is turned back, and the other side is never visited.

</details>
