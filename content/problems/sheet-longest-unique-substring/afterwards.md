<details>
<summary>What holds for the window from `start` to `i` after every step?</summary>

All its characters are different, and no longer window that ends at `i` has that property. So the best length seen on the way is the answer.

</details>

<details>
<summary>`ch` was seen before. Why is `start = last[ch] + 1` wrong without a look at where `start` is now? Give a string.</summary>

The earlier `ch` may lie in front of the window, and `start` would jump back. In `"abba"` the last `a` was seen at index 0, but the window starts at 2 by then. `start` only ever moves to the right.

</details>

<details>
<summary>Why does a window with two moving ends need only about `n` steps, although there is a loop inside a loop?</summary>

Each end passes every character at most once, so together they make at most $2n$ steps. How they are spread over the rounds does not matter.

</details>
