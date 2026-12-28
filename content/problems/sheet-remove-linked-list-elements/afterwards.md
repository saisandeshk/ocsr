<details>
<summary>You cut a node out of a linked list. Why must `prev` stay where it is?</summary>

The next node may have to go as well, as in `6 -> 6`. `prev` is the last node that is sure to stay, and it moves only when a node is kept.

</details>

<details>
<summary>You are given only the node to remove, not the one before it. How can you still take it out in one step?</summary>

Copy the value of the next node into it and cut out the next node instead. It fails for the last node, which has no next one.

</details>
