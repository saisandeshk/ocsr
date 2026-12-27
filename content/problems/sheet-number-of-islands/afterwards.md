<details>
<summary>What does the outer loop count, and what is the search inside it for?</summary>

It counts the land cells that are not marked yet, and each of them is the first of a new island. The search marks the rest of that island, so that it is counted once.

</details>

<details>
<summary>Do you mark a cell when it goes on the stack or when it comes off?</summary>

When it goes on. Otherwise several neighbors can put the same cell there before it comes off, and the stack fills with copies.

</details>
