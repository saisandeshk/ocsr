<details>
<summary>Two numbers come off the stack. Which one is the right operand?</summary>

The first one off, because it was put on last. For `+` and `*` it makes no difference, so only a test with `-` or `/` notices a mistake.

</details>

<details>
<summary>Division toward zero: what does `//` do instead, and where does `int(a / b)` fail?</summary>

`-7 // 2` is -4, because Python rounds down, and toward zero it is -3. `int(a / b)` goes through a float, which is not exact for numbers of more than about 16 digits.

</details>
