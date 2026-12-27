<details>
<summary>What is `pi[i]`, in one sentence?</summary>

The length of the longest beginning of `s` that also ends at position `i` and is shorter than the whole piece.

</details>

<details>
<summary>After a mismatch the loop goes on with `k = pi[k - 1]`. What goes wrong with `k = 0`?</summary>

A shorter beginning may still fit. At the end of `"aabaaa"` the beginning `aab` breaks, but `aa` still fits, so the last value is 2 and not 1.

</details>

<details>
<summary>How do you find a pattern in a text with it?</summary>

Compute it for `pattern + "#" + text`. Wherever it reaches the length of the pattern, an occurrence ends. The text is never read twice, so it takes about $m + n$ steps.

</details>
