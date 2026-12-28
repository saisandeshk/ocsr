<details>
<summary>You divide all values by `d`, round up and add. How does the sum change when `d` grows, and what follows for the search?</summary>

It never grows, though it may stay the same for a while. So the test `sum <= threshold` is no for small `d` and yes from some `d` on, and you look for the first yes.

</details>

<details>
<summary>Why do you search for a sum that is at most the threshold, and not for one that is equal to it?</summary>

The sum jumps. For `[1, 2, 5, 9]` it is 7 with `d = 4` and 5 with `d = 5`, so 6 never appears. A search for equality would find nothing.

</details>

<details>
<summary>For which thresholds is there no divisor at all?</summary>

For those below the number of values. Rounded up, each value gives at least 1, however large `d` is. The rules exclude this case; otherwise it needs an answer of its own before the search.

</details>
