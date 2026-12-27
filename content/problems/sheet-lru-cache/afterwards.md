<details>
<summary>Which two questions have to be answered in one step, and with what?</summary>

"Where is this key?" with a dictionary. "Which key was used the longest ago?" with a linked list in the order of use. The dictionary leads to the node in the list, so it can be moved to the end without a search. `OrderedDict` is the two in one.

</details>

<details>
<summary>Why is that list linked in both directions?</summary>

To take a node out you have to change the one before it, and only a pointer back leads there in one step.

</details>

<details>
<summary>What counts as a use, and when is nobody thrown out although the cache is full?</summary>

`get` of a key that is there, and `put`. When `put` changes a key that is already in the cache, no new place is needed.

</details>
