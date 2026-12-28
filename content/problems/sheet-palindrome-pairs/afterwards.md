<details>
<summary>`words[i] + words[j]` should be a palindrome. How do you find `j` without trying all words?</summary>

Cut the word `i` in two. If the back part is a palindrome by itself, the reverse of the front part completes it, and a dictionary knows whether that word exists. The mirror case puts the other word in front.

</details>

<details>
<summary>Two words of equal length that mirror each other are found twice. Why, and what helps?</summary>

Once by the cut before the first letter and once by the cut behind the last. A set of pairs keeps one. Or allow the empty part on one side only.

</details>

<details>
<summary>What does the empty word do in this task?</summary>

It makes a pair with every word that is a palindrome itself, in both orders. An empty string among the inputs is worth a test whenever things are joined.

</details>
