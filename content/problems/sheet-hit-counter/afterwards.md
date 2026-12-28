<details>
<summary>You count events of the last 300 seconds. Which ones do you remove, and when?</summary>

The old ones at the front, at the moment when somebody asks. Since the times never decrease, the oldest are always there, and each event is put in and taken out once.

</details>

<details>
<summary>The page gets a million hits per second. What do you store instead of the single hits?</summary>

One count for each second, so at most 300 numbers. For a longer window you take larger steps and accept that the edge is not exact.

</details>

<details>
<summary>Nobody asks for a count for a whole day. What happens in this solution, and how do you prevent it?</summary>

The deque keeps all hits of that day, because old ones are removed only when a count comes. Remove them at each hit as well.

</details>
