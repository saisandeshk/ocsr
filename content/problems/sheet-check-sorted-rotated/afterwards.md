<details>
<summary>Write a sorted list that was rotated around a circle. How often does it go down?</summary>

At most once, from the largest value to the smallest, and never when all values are equal. The smallest value stands right behind the drop.

</details>

<details>
<summary>Why does the test for a rotated sorted list also compare the last value with the first?</summary>

`[2, 1, 3, 4]` goes down only once within the list. The second drop, from 4 back to 2, is seen only when the circle is closed: `nums[(i + 1) % n]`.

</details>

<details>
<summary>The minimum of a rotated sorted list can be found in $\log n$ steps. Why can this check not be that quick?</summary>

The search trusts that the list has this form. The check has to prove it, and one value that you did not read could be the one that breaks it.

</details>
