<details>
<summary>Which matrices break a spiral that was only tried on squares?</summary>

A single row and a single column. Without the two checks before the way back, `[[1, 2, 3]]` gives 1, 2, 3, 2, 1.

</details>

<details>
<summary>How do you keep track of where you are?</summary>

With four borders that move inwards. Each side of the spiral is one loop between two of them.

</details>
