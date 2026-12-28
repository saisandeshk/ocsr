<details>
<summary>Two numbers are stored as linked lists with the ones digit first. Why is that order helpful?</summary>

The carry goes from the ones upward, in the direction in which you walk. With the highest digit first you need the digits from the back: two stacks, or both lists reversed.

</details>

<details>
<summary>Why not turn both lists into whole numbers, add those and go back?</summary>

With 100,000 digits no fixed type can hold them, and in Python the change between digits and numbers takes about $n^2$ steps. Digit by digit the work grows with the length.

</details>
