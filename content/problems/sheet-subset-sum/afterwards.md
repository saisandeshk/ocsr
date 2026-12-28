<details>
<summary>A whole number holds in its bits which sums can be reached. What does `bits | bits << x` do?</summary>

It keeps all sums and adds `x` to each. One step handles many sums at once, so in practice it is much quicker than a loop over a list, with the same idea.

</details>

<details>
<summary>What does the mask in the solution cut off, and when may you do that?</summary>

Sums above the target. Since no number is negative, they can never come down again. With negative numbers they could, and you need a set of sums or a shifted zero.

</details>

<details>
<summary>You also want to know which numbers make up the sum. What do you keep?</summary>

The row of reachable sums before each number. Then go back from the target: if it was reachable without the number, leave it out, otherwise take it and go on with the rest.

</details>
