<details>
<summary>Two equal neighbors vanish, and new neighbors meet. How does the stack know them?</summary>

What is on it is the text left so far, so its top is always the left neighbor of the next letter. No second pass over the string is needed.

</details>

<details>
<summary>`k` equal neighbors vanish instead of two. What goes on the stack?</summary>

Pairs of a letter and its count. The same letter raises the count on top, and at `k` the pair goes. The letters below meet again with the counts they had.

</details>
