<details>
<summary>Why does the XOR of `0..n` depend only on `n % 4` and `n`?</summary>

Four numbers `4k` to `4k + 3` cancel completely. So only the last incomplete group is left, and it gives `n`, `1`, `n + 1` or `0`.

</details>

<details>
<summary>How do you get the XOR from `left` to `right` out of it?</summary>

The XOR of `0..right` and that of `0..left - 1`, joined by XOR: everything below `left` appears twice and cancels. It is the subtraction of prefix sums, for an operation that undoes itself.

</details>
