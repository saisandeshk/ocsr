<details>
<summary>In a rotated list with repeated values, both ends equal the middle. Why may you drop both ends?</summary>

The middle was compared with the target before and is not it. The two ends have the same value, so they are not it either.

</details>

<details>
<summary>Which kind of list shows that no method can always be quicker than reading everything?</summary>

All ones and a single 0 somewhere. Each value that was not read could be the 0, and the ones that were read say nothing about where it is.

</details>

<details>
<summary>Only one thing about repeated values disturbs the search. Which, and how do you remove it beforehand?</summary>

The last values may equal the first one, so that the place of the cut cannot be seen. Drop values from the end while they equal the first, and the search for lists without repeats works.

</details>
