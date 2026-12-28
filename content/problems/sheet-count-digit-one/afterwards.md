<details>
<summary>You count all ones in the numbers from 1 to `n`. Why do you go through the places and not through the numbers?</summary>

At each place the digits repeat in a fixed rhythm: at the tens there are 10 ones in every 100 numbers. So you count whole periods and one part of a period.

</details>

<details>
<summary>What decides how many ones the last, incomplete period adds at a place?</summary>

The digit of `n` there. Above 1 the whole block of ones is in, at 1 only a part, `low + 1` numbers, and at 0 nothing.

</details>

<details>
<summary>The question is about the numbers from `a` to `b`. What do you compute?</summary>

The count up to `b` less the count up to `a - 1`. Counting from the start is nearly always the simpler function.

</details>
