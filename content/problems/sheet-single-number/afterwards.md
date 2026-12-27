<details>
<summary>Which rules of XOR make the pairs disappear, wherever they stand?</summary>

`x ^ x == 0`, `x ^ 0 == x`, and the order does not matter. All pairs cancel, and the single value is left.

</details>

<details>
<summary>Every other value appears three times. Why does XOR fail, and what works?</summary>

Three equal values leave one behind. Count the ones at each bit position and take the count modulo 3: what is left are the bits of the single value.

</details>
