<details>
<summary>Which word of the task allows a sliding window?</summary>

"Positive." A longer window has a larger sum, a shorter one a smaller sum, so each end knows when to move. With negative values that is no longer true.

</details>

<details>
<summary>For the shortest window you measure inside the inner loop, for the longest one behind it. Why?</summary>

The inner loop here shrinks a window that is good, so each step may be the best. For the longest window the inner loop repairs one that is not good, and only afterwards there is something to measure.

</details>
