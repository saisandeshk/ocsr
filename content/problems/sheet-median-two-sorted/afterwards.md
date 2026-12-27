<details>
<summary>What do you search for, if not for the median?</summary>

For how many values of the shorter list belong to the left half. The rest of the left half comes from the other list, so one number decides the cut.

</details>

<details>
<summary>When is a cut right?</summary>

When the last value on the left of each list is not above the first value on the right of the other one. The largest on the left and the smallest on the right then give the median.

</details>

<details>
<summary>One list has no value on one side of the cut. What do you put there?</summary>

Minus infinity on the left, plus infinity on the right. Then the comparison holds, and no case needs code of its own.

</details>
