<details>
<summary>How do two groups with equal sums become a known problem?</summary>

One group has to make half of the total. So you ask whether some of the numbers add up to `total // 2`. For an odd total the answer is no at once.

</details>

<details>
<summary>With a list `reachable[0..half]`, why does the inner loop go from large to small?</summary>

Going up, a sum that was made with this number in this round would take the same number again. Going down, every sum it reads is still from the round before.

</details>

<details>
<summary>How can one whole number take the place of that list?</summary>

Its bit `s` says whether the sum `s` can be reached. `bits | bits << x` adds `x` to all of them at once.

</details>
