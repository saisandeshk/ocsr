<details>
<summary>Rotating a linked list to the right by `k`: why does the walk to its end come first?</summary>

You need the length for `k % length`, and the last node to join it to the old head. The new last node is then the one at place `length - k`, counted from 1.

</details>

<details>
<summary>What happens when `k` is a multiple of the length and you do not return early?</summary>

The new last node is the old last one, and there is nothing behind it. The new head becomes `None` and the list seems empty.

</details>
