<details>
<summary>The width of a level counts the gaps too. How do you know how large the gaps are without storing them?</summary>

Number the places: the children of `i` are `2 * i + 1` and `2 * i + 2`. The width is the last number less the first, plus 1. A heap in a list uses the same numbers.

</details>

<details>
<summary>The numbers of the places double with each level. What happens in a language with fixed integers, and what helps?</summary>

A chain of 64 levels is enough for an overflow. Take the first number of the level away from all of them before you go on, since only differences matter.

</details>
