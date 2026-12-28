<details>
<summary>The houses stand in a circle. How do you get back to the task in a row?</summary>

The first and the last house are never both robbed. So one of them can be left out: solve the row without the first, the row without the last, and take the better one.

</details>

<details>
<summary>Which input breaks "the row without the first and the row without the last"?</summary>

A single house: both rows are empty, and the result is 0. When a trick takes something away, test the input where that is all there is.

</details>

<details>
<summary>Where else can you cut a circle open like this?</summary>

Fix one decision, solve the row for each way it can go, and compare. Painting houses in a ring works like this: fix the color of the first one, and forbid it for the last.

</details>
