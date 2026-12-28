<details>
<summary>Many questions are asked about a list that does not change. What do you do before the first one?</summary>

Read the list once and store what every question needs, here the count of each value. Then a question costs one look, and `n * q` steps become `n + q`.

</details>

<details>
<summary>You ask a `Counter` for a value that it does not have, and then a `defaultdict(int)`. What is the difference?</summary>

Both say 0, but the `defaultdict` stores the value with it and grows with every such question. That can surprise you when you count its entries afterwards.

</details>
