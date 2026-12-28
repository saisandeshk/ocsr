<details>
<summary>You know the longest palindrome around every center. How do you get the number of all palindromes?</summary>

Around each center every shorter one is a palindrome too. So a center counts as many as its longest one has layers, and the sum over all centers is the answer.

</details>

<details>
<summary>What are the signs `#` between the letters for?</summary>

Palindromes of even length have their center in a gap. With a sign in every gap each center is a position of the string, and one loop does for both kinds.

</details>

<details>
<summary>The task says `n <= 1000`. Which method would be enough, and what does that tell you about limits?</summary>

Growing outward from each of the $2n - 1$ centers takes at most about $n^2$ steps, a million here. Read the limit first: it says how clever the solution has to be.

</details>
