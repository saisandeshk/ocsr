<details>
<summary>`c` should be woven from `a` and `b`. Why does it fail to take a letter from `a` whenever it fits?</summary>

Both may fit, and only one leads on. For `a = "a"`, `b = "ab"`, `c = "aba"` the first letter has to come from `b`.

</details>

<details>
<summary>Three strings, but the table has two dimensions. Why is that enough?</summary>

Whoever has used `i` letters of `a` and `j` of `b` stands at place `i + j` of `c`. Look for numbers that follow from others before you add a dimension.

</details>

<details>
<summary>How is this a path in a grid?</summary>

A step down takes a letter from `a`, a step to the right one from `b`, and it is allowed only if the letter fits `c`. You ask whether there is a way from corner to corner.

</details>
