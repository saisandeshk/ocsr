<details>
<summary>How does the longest palindrome within a string, with letters left out, follow from a task on two strings?</summary>

It is the longest common subsequence of the string and its reverse. So a program for that task solves this one as well.

</details>

<details>
<summary>The table is about pieces `s[i..j]`. What do you compare, and in which order are the pieces computed?</summary>

The two outer letters. If they are equal, both belong to the palindrome around the inner piece, otherwise one of them is dropped. The inner piece has to come first, so `i` runs from the back.

</details>
