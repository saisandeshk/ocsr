<details>
<summary>Why is one binary search enough for both the largest value `<= target` and the smallest value `>= target`?</summary>

The two stand side by side. The lower bound gives the first value that is not smaller, and unless it equals the target, the one before it is the largest that is smaller.

</details>

<details>
<summary>You want the value of a sorted list that is closest to a target. How many candidates are left after the search?</summary>

Two: the value at the lower bound and the one before it. At the ends of the list it is only one, and that is the case to test.

</details>

<details>
<summary>When may `-1` stand for "there is none"?</summary>

Only when it cannot be a value. Here all values are 0 or more. With negative values in the list the caller could not tell the two apart, and `None` is needed.

</details>
