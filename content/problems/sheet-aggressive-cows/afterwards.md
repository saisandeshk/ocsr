<details>
<summary>"The smallest distance should be as large as possible." What do you search for, and in which direction do the answers go?</summary>

For the distance `d` itself. If a distance is possible, every smaller one is too, so the answers read yes, yes, no, no, and you look for the last yes.

</details>

<details>
<summary>To check a distance you put the first cow into the first stall. Why is nothing lost?</summary>

Take any valid placement and move its first cow to the first stall. Its distance to the others only grows. The same holds for each next cow: the earliest stall that is far enough leaves the most room.

</details>

<details>
<summary>The check finds room for more cows than there are. Why does that count as yes?</summary>

Take some away, and the distances between the rest do not shrink. That is why the test is `placed >= cows` and not `==`.

</details>
