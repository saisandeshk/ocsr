<details>
<summary>Why not balance a search tree by inserting its sorted values into a new one?</summary>

Sorted values are the worst order: each goes to the end of the right edge, and the chain is back. The middle has to come first, in every part.

</details>

<details>
<summary>A rebuild costs `n` steps. When is it a good choice, and when not?</summary>

When many changes are followed by many searches. If changes and searches take turns, a tree that repairs itself with rotations keeps the height at about $\log n$ after every change.

</details>
