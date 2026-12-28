<details>
<summary>Equal values should not give the same ordering twice. What does the rule "skip a value whose equal left neighbor is not in use" say?</summary>

Equal values are used from left to right. Of all ways to spread them over the same places, only this one is built.

</details>

<details>
<summary>The rule also gives the right list when it says "is in use" instead. Why is the version with "not in use" better?</summary>

It turns back at once, the other one only deep in the search. For eight equal values the first makes 9 calls, the other 2781.

</details>
