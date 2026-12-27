<details>
<summary>What is the extra node at the front for?</summary>

It gives the result a tail before the first real node is known, so the first one is attached like all others. It helps wherever the head itself may change.

</details>

<details>
<summary>One list is used up. Why is one assignment enough for the rest?</summary>

The rest of the other list is already linked. With Python lists it would have to be copied.

</details>
