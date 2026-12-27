<details>
<summary>Why does a min-heap keep the `k` largest values?</summary>

The answer is the smallest among the `k` largest, and a min-heap has it on top. A new value only has to be compared with that one.

</details>

<details>
<summary>Why can a value that was thrown out never be needed again?</summary>

There are `k` values at least as large, and values are only ever added.

</details>
