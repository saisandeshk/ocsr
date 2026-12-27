<details>
<summary>The function returns one thing and records another. Which, and why are they not the same?</summary>

It returns the height, which is what the parent needs. It records `left + right`, the longest path that turns at this node. A path that turns cannot be continued by the parent.

</details>

<details>
<summary>How do you recognize other tasks of this kind?</summary>

The best answer may lie entirely within one side of the tree. Then every node needs to be looked at as a possible top of it, while something simpler is passed up.

</details>
