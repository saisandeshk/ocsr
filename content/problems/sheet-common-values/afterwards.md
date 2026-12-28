<details>
<summary>Two lists, and the values that both have. Of which list do you make the set?</summary>

Of the shorter one, to save memory, and then you walk through the longer one. A lookup costs the same whatever the size.

</details>

<details>
<summary>A value that is there twice in both lists should come out twice. What replaces the set?</summary>

A count for each value: take one from the count at each hit. `Counter(a) & Counter(b)` does it and keeps the smaller count of each.

</details>

<details>
<summary>When are two pointers the better choice for this question?</summary>

When both lists are sorted already, or too large for memory: then you read each once from the front and need no set at all.

</details>
