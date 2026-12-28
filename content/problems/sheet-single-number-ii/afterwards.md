<details>
<summary>Every value comes three times, one comes once. What do `ones` and `twos` hold after each step?</summary>

For each bit, how often it has been seen, modulo 3: `ones` has a 1 where the count is 1, `twos` where it is 2. At the third time both go back to 0.

</details>

<details>
<summary>The single value appears twice instead of once, and all others three times. What do you return?</summary>

`twos`. For groups of any size `k` you count each bit modulo `k` and see what is left.

</details>

<details>
<summary>You count the ones for each of 32 places instead. What do you have to add for negative numbers?</summary>

If the highest place is left over, the result is negative: take away $2^{32}$. The version with `ones` and `twos` needs no repair in Python, since it works on whole numbers with their sign.

</details>
