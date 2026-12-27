<details>
<summary>What do you check before you reverse a group?</summary>

That it has `k` nodes. A last group with fewer stays as it is, and one that is already reversed would have to be turned back.

</details>

<details>
<summary>Which two connections have to be made around a reversed group?</summary>

The node before the group points to its old last node, and its old first node points to what follows. If you begin the reversal with `prev` at the node behind the group, the second one makes itself.

</details>
