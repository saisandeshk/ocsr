<details>
<summary>You merge two sorted lists and want each value once. Why is a look at the last value written enough?</summary>

The values come out in rising order, so all copies of one stand together, whichever list they are from.

</details>

<details>
<summary>The condition reads `i < len(a) and a[i] <= b[j]`. What happens when the two parts change places?</summary>

`a[i]` is read before you know that it exists, and once `a` is used up that is an error. `and` stops at the first part that is false, so the guard comes first.

</details>
