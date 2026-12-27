<details>
<summary>What do you have to know about all the houses before this one?</summary>

Two numbers: the best total when the last house was robbed, and when it was not. Nothing else has an influence on what comes.

</details>

<details>
<summary>Why not take every second house? Give an example.</summary>

In `[5, 1, 1, 5]` every second house gives 6, wherever you begin, and the answer is 10.

</details>

<details>
<summary>Why are the two values updated in one line?</summary>

The new `take` needs the old `skip`. Updated one after the other, the second would use the new value of the first.

</details>
