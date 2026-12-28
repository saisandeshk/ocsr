<details>
<summary>A part of a linked list is reversed by moving one node at a time right behind `prev`. Which node never has to be looked for again?</summary>

The first node of the part, `cur`. Each move puts its next node to the front, so `cur` slides to the back by itself and in the end points to what follows the part.

</details>

<details>
<summary>What does this way save compared with cutting the part out and reversing it?</summary>

The list is whole after every round, so no ends have to be joined afterwards. `prev` keeps pointing to the front of the part, and the rest hangs on `cur`.

</details>
