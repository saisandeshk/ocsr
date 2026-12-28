<details>
<summary>People in a circle, every `k`-th goes. How does the answer for `m` people follow from the one for `m - 1`?</summary>

After the first one has gone, `m - 1` are left, and the counting begins `k` places further. So the survivor stands at `(position + k) % m`. No circle has to be simulated.

</details>

<details>
<summary>Why do you count the places from 0 and add 1 only at the end?</summary>

`%` gives numbers from 0 to `m - 1`. With places from 1 on, the last place would come out as 0, and every step would need a repair.

</details>

<details>
<summary>For which `k` is there a formula without a loop?</summary>

For `k = 2`: with $2^p$ as the largest power of two up to `n`, person $2(n - 2^p) + 1$ stays. When `n` is a power of two, that is person 1.

</details>
