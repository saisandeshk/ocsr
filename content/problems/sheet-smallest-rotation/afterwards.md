<details>
<summary>How do you find out whether many strings are rotations of each other, without comparing all pairs?</summary>

Write each as its smallest rotation and use that as a key. A normal form turns "the same in some sense" into "equal".

</details>

<details>
<summary>Two starts are compared, and they differ after `k` equal letters. Why may the loser skip `k + 1` places?</summary>

Each start in between loses too: the start with the same offset from the winner gives a smaller rotation. So nothing is read twice, and it takes about `2n` steps.

</details>
