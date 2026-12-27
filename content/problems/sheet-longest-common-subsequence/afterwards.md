<details>
<summary>What do you compare at each cell of the table, and what follows?</summary>

The last characters of the two pieces. If they are equal, both belong to the answer: one more than without them. If not, one of the two is not needed, so you take the better of leaving out the one or the other.

</details>

<details>
<summary>The common part has to be in one piece. What changes?</summary>

A mismatch sets the cell to 0, because nothing can be carried on, and the answer is the largest cell and not the last one.

</details>

<details>
<summary>How do you get the subsequence itself?</summary>

Keep the whole table and walk back from its last cell: diagonally where the characters are equal, otherwise to the larger neighbor. With two rows only, that way back is lost.

</details>
