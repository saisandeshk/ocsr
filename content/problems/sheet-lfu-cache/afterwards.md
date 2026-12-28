<details>
<summary>The cache throws out the key with the fewest uses. How do you know the lowest count without searching?</summary>

A new key has the count 1, so after every insertion the lowest is 1. When the last key of the lowest group is used, it moves up by one, and so does the lowest count.

</details>

<details>
<summary>Several keys have the same count. What keeps them in the right order?</summary>

Each count has a group of its own, ordered by the last use. A key that is used goes to the end of the next group, and the front of the lowest one is thrown out.

</details>

<details>
<summary>What is the weakness of counting uses, compared with looking at the last use?</summary>

A key that was popular long ago keeps its high count and blocks a place for good. Real caches let counts fade with time or count only recent uses.

</details>
