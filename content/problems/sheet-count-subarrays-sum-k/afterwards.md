<details>
<summary>Why does the dictionary start with `{0: 1}`?</summary>

For the runs that begin at index 0. Their sum is the prefix itself, so `prefix - k` is 0, the sum of the empty prefix, and that exists once.

</details>

<details>
<summary>Why does a sliding window not work here?</summary>

Values can be negative, so a longer window may have a smaller sum, and neither end knows which way to go. Prefix sums do not care about signs.

</details>

<details>
<summary>Do you look up first or store first? Which `k` shows the difference?</summary>

Look up first. With `k = 0` a prefix that is stored before the lookup finds itself and counts an empty run.

</details>
