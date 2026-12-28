<details>
<summary>You choose `k` of the numbers 1 to `n` in rising order. Where may the loop for the next number stop?</summary>

At `n - need + 1`, with `need` numbers still missing. Beyond it too few numbers are left. Without this bound the result is the same, but the search walks into many dead ends.

</details>

<details>
<summary>Why does each combination appear once, although nobody checks for repeats?</summary>

The next number is always larger than the last one, so a combination can be built in one order only. Fixing an order is the usual way to list sets.

</details>
