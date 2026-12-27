<details>
<summary>Around how many centers do you have to look in a string of `n` letters?</summary>

$2n - 1$: every letter, and every gap between two letters. A palindrome of even length, such as `"abba"`, has its center in a gap.

</details>

<details>
<summary>Growing outward from every center: what does it cost, and for which string?</summary>

About $n^2$ steps for a string of equal letters, where every center grows until it meets an edge. It needs no extra memory. A table over all pairs has the same time and needs $n^2$ of it.

</details>
