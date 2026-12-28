<details>
<summary>You look for all windows that are a rearrangement of `p`, with one number per window instead of 26 counts. How?</summary>

Give every letter a large random number and add up those in the window. Rearrangements have equal sums, and different windows hardly ever do. Compare the counts only when the sums agree.

</details>

<details>
<summary>Instead of letters, `p` is a set of words, all of length `w`, that stand in `s` in any order without gaps. How do you slide then?</summary>

In steps of `w`, with counts of words instead of letters. A match may begin at any place, so there are `w` such walks, one for each start from 0 to `w - 1`.

</details>

<details>
<summary>Why is the window compared only from index `m - 1` on, and when does the first letter have to go?</summary>

Before that it is shorter than `p`. From index `m` on the letter at `i - m` leaves, before the comparison. Try it with a match at the very start and one at the very end.

</details>
