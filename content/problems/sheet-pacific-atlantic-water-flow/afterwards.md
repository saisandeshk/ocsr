<details>
<summary>From which cells can water reach the ocean? Why do you walk uphill from the coast?</summary>

Two walks from the coasts reach each cell at most once per ocean. Following the water down from every cell would repeat nearly the same ways for each start.

</details>

<details>
<summary>Why can you not work out each cell from its lower neighbors with a function that remembers its results?</summary>

Cells of equal height flow into each other, so the function would ask itself in a circle. A search with a set of visited cells does not mind circles.

</details>
