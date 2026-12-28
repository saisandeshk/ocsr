<details>
<summary>Each cell has a height, and the highest cell on the way counts. Why may a cell be marked when it goes into the heap, not only when it comes out?</summary>

Its cost is the larger of its own height and the cost of the cell you come from, and cells come out with rising costs. So the first way to it is the best. If the step between two cells had a cost of its own, a later way could be better.

</details>

<details>
<summary>Which cells does the answer depend on, besides those in the middle of the path?</summary>

The first and the last. You begin with the height of the start, not with 0, and the end must be under water too. A grid of one cell shows whether you thought of it.

</details>
