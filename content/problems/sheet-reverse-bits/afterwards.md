<details>
<summary>You turn 32 bits around. Why must the loop run 32 times and not only while `n` is not 0?</summary>

The leading zeros become zeros at the end. With `while n` the number 1 stays 1 instead of $2^{31}$. The width belongs to the task, not to the number.

</details>

<details>
<summary>How do you turn 32 bits around in five steps instead of 32?</summary>

Swap the two halves of 16 bits, then the bytes within them, then groups of 4, 2 and 1. Each step moves all groups at once, with a mask and two shifts.

</details>
