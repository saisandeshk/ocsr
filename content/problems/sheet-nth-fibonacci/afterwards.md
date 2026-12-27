<details>
<summary>Why does the direct recursion take so long, although there are only `n` different questions?</summary>

It asks the same ones again and again: `fib(40)` calls `fib(20)` 10,946 times. Keep each answer when you have it, or go up from the small ones, and `n` additions are enough.

</details>

<details>
<summary>You go up from the small ones. How many earlier values do you have to keep?</summary>

Two, because each step reads only the last two. The same saving works for many tables in dynamic programming: keep only the rows that the next step reads.

</details>
