<details>
<summary>A row number bounces between the first and the last row. Which case breaks the turning, and why?</summary>

A single row: it is the first and the last at once. The direction is set to down, and the next letter goes to a row that does not exist. Such a case is answered before the loop.

</details>

<details>
<summary>How do you find the row of letter `i` in the zigzag without walking there?</summary>

The pattern repeats after `p = 2 * (rows - 1)` letters. With `m = i % p` the row is `m` on the way down and `p - m` on the way up, so it is `min(m, p - m)`. Whatever bounces has a period.

</details>
