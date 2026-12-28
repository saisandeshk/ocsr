<details>
<summary>One water cell may become land. How do you know in a few steps how large the island around it gets?</summary>

Give every island a number and note its size once. For a water cell, add the sizes of the islands beside it, and 1 for the cell itself.

</details>

<details>
<summary>Why are the numbers of the neighboring islands put into a set?</summary>

The same island may touch the cell on several sides. In `[[1, 0, 1], [1, 1, 1]]` it does so on three, and its 5 cells would be counted three times.

</details>

<details>
<summary>Which grid needs an answer although no cell can be changed?</summary>

One without water. The loop over the water cells finds nothing, so the best size has to begin with the largest island.

</details>
