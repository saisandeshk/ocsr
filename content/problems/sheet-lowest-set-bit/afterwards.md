<details>
<summary>Why does `n & -n` leave exactly the lowest 1 of `n`?</summary>

`-n` is the same as turning all bits around and adding 1. The addition runs through the low zeros and stops at the lowest 1. Above it all bits are opposite, so only this one is common.

</details>

<details>
<summary>What is the difference between `n & -n` and `n & (n - 1)`?</summary>

The first keeps only the lowest 1, the second removes it. Together they walk through the ones of a number: take one, remove it, go on.

</details>

<details>
<summary>Where does this one bit help in larger tasks?</summary>

In a Fenwick tree it says how long a stretch is and which entry comes next. After XOR over all values it separates the two that appear once. In a search over sets it names the next free place.

</details>
