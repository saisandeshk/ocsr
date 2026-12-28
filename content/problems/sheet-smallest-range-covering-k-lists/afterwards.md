<details>
<summary>A range should contain a value of each of `k` sorted lists. You hold one value per list. Which one do you move on, and why?</summary>

The smallest. Moving another one can only raise the upper end and leaves the lower one where it is. So with the smallest in place, this range is the best it can have.

</details>

<details>
<summary>The heap knows the smallest value. Where does the largest one come from?</summary>

From one variable. Values only grow when a pointer moves on, so a comparison with the new value is enough.

</details>

<details>
<summary>How does the same question become a sliding window?</summary>

Sort all values together, each with the number of its list. You look for the shortest window that contains every number, like the shortest piece of text with all wanted letters.

</details>
