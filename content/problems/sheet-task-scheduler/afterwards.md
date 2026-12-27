<details>
<summary>Which tasks decide how long it takes?</summary>

The most frequent ones. If they appear `m` times, they make `m - 1` blocks of `n + 1` units, and a last block that holds only the tasks that appear `m` times.

</details>

<details>
<summary>Why is the answer the maximum of that and `len(tasks)`?</summary>

With many different tasks the blocks are more than full, and nothing waits. Then every unit does a task, and no plan is shorter than the number of tasks.

</details>
