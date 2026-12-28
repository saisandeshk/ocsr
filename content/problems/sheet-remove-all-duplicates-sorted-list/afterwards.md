<details>
<summary>Every value that appears more than once should vanish completely. What do you need that keeping one of each does not need?</summary>

The last node that is sure to stay, because the first of a group must go too, and an extra node in front, because the head may belong to such a group.

</details>

<details>
<summary>A group of repeats has been skipped. Why does `prev` not move onto the node behind it?</summary>

That node may be the first of the next group, as in `1 -> 1 -> 2 -> 2`. Only a node that differs from its next one is safe.

</details>
