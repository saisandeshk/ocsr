<details>
<summary>How do you add two numbers with bit operations only? What do `a ^ b` and `(a & b) << 1` stand for?</summary>

The first is the sum without carries, the second is all carries, each one place further left. Add these two in the same way until there is no carry left.

</details>

<details>
<summary>Why does the loop run at most 32 times for 32 bits?</summary>

Each round fills one more place on the right of the carry with a 0 that stays there. After 32 rounds nothing of it is left within the width.

</details>

<details>
<summary>Without a mask the loop never ends for -1 and 1 in Python. Why?</summary>

-1 is an endless row of ones there, and the carry wanders to the left forever. The mask makes a register of 32 bits, and at the end the highest bit says whether the result is negative.

</details>
