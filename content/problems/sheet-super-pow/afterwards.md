<details>
<summary>The exponent is given as a list of decimal digits. What does one more digit `d` do to the power so far?</summary>

The old exponent becomes ten times as large, plus `d`: take the result to the power of 10 and multiply by `a` to the power of `d`. It is the way in which you read a number digit by digit, one level up.

</details>

<details>
<summary>How do you get the remainder of a gigantic number that comes as a string of digits?</summary>

`r = (r * 10 + digit) % m` for each digit. The number itself is never built.

</details>
