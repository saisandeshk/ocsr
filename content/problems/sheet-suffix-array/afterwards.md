<details>
<summary>How do you find a pattern in a text once the sorted positions of its suffixes are known?</summary>

Every occurrence is the beginning of a suffix, and those that begin with the pattern stand side by side. Two binary searches give the first and the last. The text is prepared once, for any number of patterns.

</details>

<details>
<summary>Why not call `sorted` with the suffixes as keys?</summary>

Each key is a copy, together about $n^2/2$ letters, and for a text of equal letters each comparison reads nearly all of them. For 10,000 letters that may still pass, for a million it does not.

</details>

<details>
<summary>The suffixes are sorted by their first 4 letters. How do you get the order by the first 8 without reading letters?</summary>

The next 4 letters of a suffix are the first 4 of another one, whose rank is known. So you sort by pairs of ranks, and the length doubles with each round.

</details>
