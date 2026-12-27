<details>
<summary>Why `max(0, gain(child))`?</summary>

A side with a negative sum only makes the path worse, so the path leaves it out and ends at this node.

</details>

<details>
<summary>Why does `best` start with a value of the tree and not with 0?</summary>

A path cannot be empty. When all values are negative, the answer is the largest of them.

</details>

<details>
<summary>What goes to the parent, and what is only recorded?</summary>

The parent gets the node with its better side, because the path can go on from there. Recorded is the node with both sides: a path that has its highest point here.

</details>
