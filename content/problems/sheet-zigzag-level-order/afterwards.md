<details>
<summary>Every second level should be read backward. Why do you turn the finished level and not the order in the queue?</summary>

The queue has to hand on the children in their natural order, or the next levels come out mixed. Turn only what is written, not what steers the walk.

</details>

<details>
<summary>How do you avoid even the reversal of a level?</summary>

Write into a `deque`, on alternate levels at the front, or fill a list of known length from the back. The number of steps stays the same, so this is a matter of taste.

</details>
