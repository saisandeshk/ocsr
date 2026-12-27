<details>
<summary>What does the last value of the prefix function tell you about a repeated block?</summary>

`n - pi[-1]` is the smallest step by which `s` can be moved onto itself. If that step is smaller than `n` and divides it, `s` consists of blocks of that length.

</details>

<details>
<summary>The one-line answer is `s in (s + s)[1:-1]`. Why are the two ends cut off?</summary>

`s + s` always contains `s` at its beginning and at its end. Found anywhere else, `s` was moved onto itself, and that happens only when it repeats a block.

</details>
