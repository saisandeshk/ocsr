<details>
<summary>With `e` eggs and `d` drops: how many floors can you check, and why is that a better question than the original one?</summary>

`reach(d, e) = reach(d - 1, e - 1) + reach(d - 1, e) + 1`: the floors below if it breaks, those above if it holds, and this one. No search for the best floor is needed.

</details>

<details>
<summary>What are the answers for one egg and for as many eggs as you like?</summary>

With one egg you have to go up floor by floor, so 100 floors take 100 drops. With enough eggs you halve, and 100 floors take 7. Two eggs need 14.

</details>

<details>
<summary>A task asks for the smallest effort that reaches a given result. What is worth trying?</summary>

Turn it around: how much can be reached with a given effort? Then raise the effort until it is enough. The table often becomes smaller, because the effort is a small number.

</details>
