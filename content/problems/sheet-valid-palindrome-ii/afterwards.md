<details>
<summary>One letter may be deleted to make a palindrome. Why do you have to try both sides at the first difference?</summary>

A rule such as "delete the left one" fails: `"aab"` needs the right one to go. After that choice no more deletion is left, so two plain checks settle it.

</details>

<details>
<summary>Why is the first difference from the outside the place where the deletion has to happen?</summary>

All pairs outside of it match already. If deleting a letter further out gives a palindrome, that letter belongs to a run of equal ones that reaches this place, and deleting one here gives the same string.

</details>

<details>
<summary>Up to `k` letters may be deleted. What becomes of the two tries, and what do you use then?</summary>

Two tries at each difference make up to $2^k$ paths. For larger `k` ask for the longest palindrome that is a subsequence: it needs a length of at least `n - k`, and a table finds it in $n^2$ steps.

</details>
