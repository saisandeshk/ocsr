<details>
<summary>A grid has blocked cells, and you count paths. Which mistake happens in the first row?</summary>

Filling it with ones. Behind a blocked cell no path arrives any more, so the ones have to stop there. Letting the general rule run from a single 1 at the start gets it right.

</details>

<details>
<summary>With one row for the whole table, why must a blocked cell be set to 0?</summary>

Otherwise the entry of the cell above stays there, and its paths run through the wall.

</details>
