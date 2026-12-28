<details>
<summary>You look for the largest rectangle of ones in a grid. How does a row become a histogram?</summary>

For each column, count the ones that stand without a gap upward from this row. Every rectangle has a lowest row, and in that row it is a rectangle under these bars.

</details>

<details>
<summary>A cell is 0. Why does its bar fall to 0 and not stay at the height above it?</summary>

The rectangle has to stand on this row, and the 0 is a hole at its foot. The ones above were already looked at in the rows where they ended.

</details>
