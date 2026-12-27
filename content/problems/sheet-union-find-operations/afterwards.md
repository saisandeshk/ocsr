<details>
<summary>What says that two items are in the same group?</summary>

That they have the same root. The items themselves know only their parent.

</details>

<details>
<summary>What goes wrong when `union(a, b)` sets `parent[a] = b`?</summary>

`a` leaves its old group, together with what hangs below it, and the rest of that group stays behind. The roots have to be joined: `find(a)` and `find(b)`.

</details>

<details>
<summary>What can this structure not do, and how do you get around it?</summary>

It cannot take a union back. When a task removes connections and all steps are known, go through them from the end: removing becomes adding.

</details>
