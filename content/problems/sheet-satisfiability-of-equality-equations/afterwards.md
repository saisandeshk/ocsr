<details>
<summary>You get equations such as `a==b` and `a!=c` in any order. Why two passes?</summary>

All equalities have to be known first. In one pass `["a!=b", "a==b"]` goes through, because at the first equation the two are not yet joined.

</details>

<details>
<summary>Why may only `==` join two groups, and what does `!=` do?</summary>

Being equal carries over: from `a==b` and `b==c` follows `a==c`. From two inequalities nothing follows. So they are only questions to the finished groups.

</details>

<details>
<summary>There were only two possible values, 0 and 1. What would change?</summary>

Then `a!=b` and `b!=c` force `a==c`. It becomes a coloring with two colors, and an odd circle of inequalities is a contradiction.

</details>
