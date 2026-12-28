<details>
<summary>Cars drive on one lane and cannot overtake. In which order do you look at them, and which number of each car matters?</summary>

From the one nearest the target backward, and the time it would need with a free road. A car that needs no more time than the one ahead catches up with it.

</details>

<details>
<summary>Why is one number enough while you go through the cars, the largest time so far?</summary>

A fleet arrives when its slowest car does. The next car either joins the fleet right ahead or starts a new one, and fleets further ahead arrived earlier.

</details>

<details>
<summary>The times are fractions. How do you compare two of them without floats?</summary>

Multiply crosswise: `a / b > c / d` is the same as `a * d > c * b` when `b` and `d` are positive. Equal times then count as equal, which decides whether two cars are one fleet.

</details>
