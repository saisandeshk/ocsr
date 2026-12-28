<details>
<summary>How do you write a reader for "spaces, then a sign, then digits" so that no case is forgotten?</summary>

One index that only moves forward, and one small loop or `if` for each part. Each of them asks first whether the end is reached, so `""`, `"   "` and `"+"` need no code of their own.

</details>

<details>
<summary>Why does the test say `"0" <= ch <= "9"` and not `ch.isdigit()`?</summary>

`isdigit` is also true for signs such as `²`, for which `int` fails. Name exactly the characters that you mean.

</details>

<details>
<summary>The value has to stay within 32 bits. In a language with fixed integers, when do you check that?</summary>

Before the next digit is added: if the value is above `(limit - digit) // 10`, it would not fit. Afterwards it is too late, the number has already wrapped around.

</details>
