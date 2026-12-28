<details>
<summary>Which list with a negative value breaks the ordinary window for "sum at least `k`"?</summary>

`[-1, 1]` with `k = 1`: the window has the sum 0 and never reaches 1, so it never drops the -1. The answer is the 1 alone.

</details>

<details>
<summary>The deque holds possible starts with their prefix sums. Why may a start go once it has been used?</summary>

It was good enough for this end. Every later end would only make the run longer, and you look for the shortest.

</details>

<details>
<summary>A new prefix sum is smaller than the last one in the deque. Why does the last one go?</summary>

The new start lies further right and has the smaller sum before it. For every later end it gives a shorter run with a larger sum, so the old one can never be the best.

</details>
