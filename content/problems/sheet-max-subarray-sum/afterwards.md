<details>
<summary>What does `cur` hold after each step of the loop, in one sentence?</summary>

The largest sum of a run that ends exactly at this value. Every run ends somewhere, so the best of all these is the best run.

</details>

<details>
<summary>Which list breaks a version that starts with `best = 0`?</summary>

One with negative values only, such as `[-3, -1, -2]`. The answer is `-1`. A start at 0 returns 0, the sum of an empty run, which is not allowed here. Start with the first value.

</details>

<details>
<summary>When does the loop begin a new run, and why can it forget everything before?</summary>

When the sum up to here is negative, because then `x` alone is larger than `cur + x`. A run that crossed this point would become larger by dropping its front part, so the best one does not cross it.

</details>
