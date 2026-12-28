<details>
<summary>Which property must a condition have so that a sliding window finds the longest good piece?</summary>

Every part of a good piece is good too. "At most `k` different letters" has it, and so has "no letter twice". "Exactly `k`" and "at least `k`" do not, since a shorter piece may fail.

</details>

<details>
<summary>A letter leaves the window and its count falls to 0. Why is its entry deleted?</summary>

`len(count)` is meant to be the number of different letters in the window. An entry with 0 would still be counted, and the window would shrink too far.

</details>
