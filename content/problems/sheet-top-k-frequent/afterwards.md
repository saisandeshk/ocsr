<details>
<summary>The task falls into two steps. Which are they, and which one can be done in less than $n \log n$?</summary>

Count, then select. Counting is one pass. Selecting takes $n \log k$ with a heap of size `k`, or `n` steps with buckets: no frequency is above `n`, so `n + 1` buckets put the values in order of frequency.

</details>

<details>
<summary>Equal frequencies: the smaller value first. What is the key?</summary>

`(-count, value)`. The larger count goes first because of the minus, and among equals the smaller value. Without a rule the order would depend on the input.

</details>
