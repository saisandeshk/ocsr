<details>
<summary>You want the value that is most frequent, and among ties the smallest. How do you write that in one key?</summary>

`min(counts, key=lambda v: (-counts[v], v))`. Bring both wishes into the same direction, here "as small as possible", with a minus in front of the one that goes the other way.

</details>

<details>
<summary>The values come one by one, and after each you name the most frequent. Why is that less work than naming the least frequent?</summary>

Only the newest value can take over the first place, so one comparison is enough. The least frequent may be any other value, as soon as its rival grows.

</details>
