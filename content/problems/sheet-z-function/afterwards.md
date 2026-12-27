<details>
<summary>What do `left` and `right` keep, and what does that save?</summary>

The match that reaches farthest to the right. Inside it the text is a copy of the beginning, so `z[i - left]` can be taken over, up to the border. Only behind the border letters are compared.

</details>

<details>
<summary>How do you find a pattern in a text with it?</summary>

In `pattern + "#" + text`, every place with the value `len(pattern)` is an occurrence.

</details>
