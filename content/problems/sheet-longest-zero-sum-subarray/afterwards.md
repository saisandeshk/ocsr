<details>
<summary>The same prefix sum comes up a second time. What do you know about the values in between?</summary>

They add up to 0. So "is there a run with sum 0" is the question whether a prefix sum repeats, and the empty prefix with its 0 counts as well.

</details>

<details>
<summary>You look for the longest run with as many zeros as ones. How does it become a sum of 0?</summary>

Count each 0 as -1. For three kinds, equally many of each, take a pair of differences as the key of the dictionary.

</details>
