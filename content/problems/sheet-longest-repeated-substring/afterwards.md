<details>
<summary>You look for the length of the longest piece that occurs twice. Why can you search among the lengths by halving?</summary>

If a piece of length 5 occurs twice, its first 4 letters do so too. For a given length you slide a rolling hash over the string and keep a set of what you have seen.

</details>

<details>
<summary>Two pieces have the same rolling hash. What do you still have to do?</summary>

Compare the letters. Different pieces can have the same hash, and with 20,000 pieces and a small modulus that even becomes likely.

</details>

<details>
<summary>You have all endings of the string in dictionary order. Where is the answer?</summary>

Between two neighbors: a repeated piece is the common beginning of two endings, and endings with the same beginning stand side by side. So you compare each one only with the next.

</details>
