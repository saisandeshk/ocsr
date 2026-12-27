<details>
<summary>There is a `while` inside a `for`. Why is it still `n` steps?</summary>

It starts only at the beginning of a run, where `x - 1` is missing. So each value is counted in one run, once.

</details>

<details>
<summary>What happens when you drop the test for `x - 1`, and for which list?</summary>

For `1, 2, ..., n` every value counts all the way up to `n`, which makes about $n^2/2$ steps. The answer is still right, and that is why small tests do not notice.

</details>

<details>
<summary>Why does the loop go through the set and not through the list?</summary>

A first value that appears often would count the same run each time. With `n/2` ones and the numbers from 1 to `n/2` that is about $n^2/4$ steps.

</details>
