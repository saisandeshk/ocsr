<details>
<summary>The largest odd number within a string of digits: which single digit do you look for, and why do you keep everything before it?</summary>

The last odd one, since only the last digit decides whether a number is odd. More digits in front never make a number smaller, so the piece begins at the start.

</details>

<details>
<summary>The number has to be a multiple of 3 instead of odd. Why does the walk from the right no longer work?</summary>

Now all digits count, through their sum. You need two places where the sum of the digits up to there leaves the same remainder: prefix sums modulo 3, as far apart as possible.

</details>
