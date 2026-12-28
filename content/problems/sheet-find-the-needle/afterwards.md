<details>
<summary>For which text and pattern does comparing at every start take as long as it can?</summary>

Equal letters with a different one at the end of the pattern, such as `aaaa...` and `aaab`. Nearly the whole pattern is compared at every place, $m \cdot n$ steps. In ordinary texts the first letter mostly decides.

</details>

<details>
<summary>The pattern breaks off after some letters. What does the better method know at this moment without looking back?</summary>

The letters it has read, since they equal the beginning of the pattern. So it knows how far a shorter beginning still fits, and the text never has to be read again. That also makes it right for a stream.

</details>
