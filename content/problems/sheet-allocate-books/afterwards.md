<details>
<summary>Things stand in a row and are cut into `k` pieces so that the largest sum of a piece is as small as possible. Under which names do you meet this?</summary>

Books for students, boards for painters, packages for days, an array split into `k` parts. All of them have the same search: guess a limit, fill pieces up to it, count them.

</details>

<details>
<summary>Every student must get at least one book. Why may the check still say yes when fewer students are enough?</summary>

There are at least as many books as students, so some pieces can be cut further. Cutting a piece never makes the largest sum larger.

</details>

<details>
<summary>What changes when the books may be handed out in any order, not as runs of neighbors?</summary>

Filling up to the limit in the given order is then no longer the best plan, and the check itself becomes hard: no quick exact method is known. "Consecutive" is the word that makes this task solvable.

</details>
