<details>
<summary>One position reads, another writes. What is true for everything before the writing position, and what is left to do at the end?</summary>

It holds the values other than 0, in their old order. At the end the places from there on are filled with zeros.

</details>

<details>
<summary>Why not swap each 0 with the last value?</summary>

That brings the values from the end to the front: `[0, 1, 2]` becomes `[2, 1, 0]`. It is fine only where the order does not matter.

</details>
