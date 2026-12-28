<details>
<summary>You go back three pages and then visit a new one. What happens to the pages ahead, and where else is that the rule?</summary>

They are forgotten. Undo and redo in an editor work the same way: after a new change there is nothing left to redo.

</details>

<details>
<summary>How do you build the same history from two stacks?</summary>

One with the pages behind you, one with those ahead. Back and forward move a page from one to the other, and a visit empties the second. A list with one index does the same and can jump `k` pages at once.

</details>

<details>
<summary>A visit deletes all pages ahead. How do you avoid even that?</summary>

Overwrite the next place and remember where the valid part ends. Deleting then changes one number. The old entries stay in memory, but nobody reads them.

</details>
