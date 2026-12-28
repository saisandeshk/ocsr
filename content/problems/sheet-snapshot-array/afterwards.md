<details>
<summary>A snapshot of an array with 100,000 places should cost one step. What do you store?</summary>

For each place only its changes, with the number of the snapshot that will contain them. A snapshot then only raises a counter, and a question searches in the changes of one place.

</details>

<details>
<summary>A place is set three times between two snapshots. How many entries remain, and why?</summary>

One: nobody can ask for the states in between. The last entry with the current number is overwritten.

</details>

<details>
<summary>Where do you know this idea from?</summary>

From version control and from databases that let readers see an old state while others write. Keep what changed and when, not a copy of everything.

</details>
