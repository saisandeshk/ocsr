<details>
<summary>Which questions about every window of fixed length can be answered by adding one value and taking one away?</summary>

Those whose result can be undone: sums, averages, counts, XOR. A maximum cannot be undone when it leaves the window, so it needs a deque.

</details>

<details>
<summary>The best sum starts at 0. For which list is that wrong?</summary>

For negative values: `[-3, -1, -2]` with `k = 2` has the best sum -3. Start with the sum of the first window.

</details>
