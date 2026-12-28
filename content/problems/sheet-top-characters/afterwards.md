<details>
<summary>`Counter.most_common(k)` seems to do the whole job. When does it give the wrong order?</summary>

For equal counts it keeps the order in which the letters first appeared: `"zzyyx"` gives `z` before `y`. If the task has a rule for ties, write it into the key yourself.

</details>

<details>
<summary>Sorting costs $n \log n$. Why does it not count here?</summary>

You sort the different letters, at most 26, not the text. Ask what is being sorted before you look for something quicker.

</details>
