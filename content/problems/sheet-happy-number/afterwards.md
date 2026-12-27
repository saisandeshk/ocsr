<details>
<summary>"Repeat until it reaches 1 or runs in a circle." How do you notice the circle without storing what you have seen?</summary>

Send two walkers along the same sequence, one taking one step and the other two. In a circle the fast one catches up with the slow one. It is the cycle of a linked list, with a function in place of `next`.

</details>

<details>
<summary>Why can the sequence not grow forever?</summary>

A number with `d` digits goes to at most $81d$. With four digits or more that is smaller than the number itself, and with three it is at most 243. So it stays below 244 from then on, and among so few numbers one has to come back.

</details>
