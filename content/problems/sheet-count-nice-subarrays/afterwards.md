<details>
<summary>You count runs with exactly `k` odd numbers. How do you make a task out of it that you know?</summary>

Replace each odd number by 1 and each even one by 0. Then it asks for runs with the sum `k`, and prefix sums with a dictionary answer it, or two windows with "at most".

</details>

<details>
<summary>"Exactly `k`" is "at most `k`" less "at most `k - 1`". What happens for `k = 0`?</summary>

"At most -1" has to be 0, and it needs a line of its own. No window is good then, not even the empty one, and the loop that shrinks it would run out of the list.

</details>

<details>
<summary>You know the positions of all odd numbers. How many runs contain exactly the odd numbers from the `i`-th to the `j`-th?</summary>

The gap before the `i`-th times the gap behind the `j`-th. The left end and the right end are chosen independently, so the counts multiply.

</details>
