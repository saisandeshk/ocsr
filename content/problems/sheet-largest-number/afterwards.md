<details>
<summary>Why is it wrong to sort the numbers as strings from high to low?</summary>

`"30"` is above `"3"` in dictionary order, which gives 303, but 330 is larger. What counts is which of `a + b` and `b + a` is larger.

</details>

<details>
<summary>Which input needs a case of its own at the end?</summary>

Zeros only: `[0, 0]` joins to `"00"`, and the answer is `"0"`.

</details>
