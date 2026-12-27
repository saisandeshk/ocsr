<details>
<summary>Why is one dictionary from the letters of `s` to those of `t` not enough? Give a pair.</summary>

It misses two letters that become the same one. For `"ab"` and `"cc"` it holds a to c and b to c without a contradiction, but the strings are not isomorphic. You need the way back as well.

</details>

<details>
<summary>How do you do it without the two dictionaries?</summary>

Write down for each position where its letter appeared first. `"paper"` gives 0, 1, 0, 3, 4, and so does `"title"`. Two things have the same shape when these patterns are equal, whatever the letters are called.

</details>
