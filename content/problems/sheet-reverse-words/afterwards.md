<details>
<summary>What is the difference between `s.split()` and `s.split(" ")`?</summary>

Without an argument it splits at runs of spaces and leaves out empty pieces. With `" "` it splits at every single one: `"a  b"` gives `["a", "", "b"]`.

</details>

<details>
<summary>The words of a text should change their order in place, in one array of characters. How?</summary>

Reverse the whole array, then each word by itself. The first step puts the words in the right order, and the second turns their letters back. Rotating a list in place works in the same way.

</details>
