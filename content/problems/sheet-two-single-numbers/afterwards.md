<details>
<summary>After XOR over all values you have `a ^ b`. How does one of its ones help you?</summary>

At that bit `a` and `b` differ. Split the values by it: both copies of a pair go to the same side and cancel, and `a` and `b` go to different sides. XOR over each side gives one of the two.

</details>

<details>
<summary>What does `x & -x` give?</summary>

The lowest 1 of `x`, alone. In `-x` all bits above it are turned around, so nothing else is common to both.

</details>
