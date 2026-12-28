<details>
<summary>Why does finding the first letter that is unique take two passes?</summary>

At its first appearance you cannot know whether a letter comes again. One pass learns everything, the second one asks.

</details>

<details>
<summary>The string is very long, and the alphabet is small. How do you save the second pass over the string?</summary>

Store the first position beside each count. Then look through the letters of the alphabet and take the smallest position among those with the count 1.

</details>
