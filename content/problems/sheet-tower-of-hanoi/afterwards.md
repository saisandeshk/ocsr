<details>
<summary>In the tower of Hanoi the biggest disk has to move once. What must be true at that moment, and which smaller task follows?</summary>

All other disks stand on the third peg. So the plan is: bring `k - 1` disks to the spare peg, move the big one, bring the `k - 1` disks on top of it.

</details>

<details>
<summary>A recursive function calls itself for `k - 1` disks. What do you rely on instead of following the calls?</summary>

On what the function promises: `move(k, a, b, c)` brings `k` disks from `a` to `b`, whatever larger disks lie below them. If the case `k == 0` is right and each step uses only that promise, the whole is right.

</details>

<details>
<summary>With a fourth peg, does the same recursion still give the fewest moves?</summary>

No. Three disks then need 5 moves instead of 7, because two of them can be parked on two different pegs. What was proved for three pegs relied on there being only one place to put the rest.

</details>
