<details>
<summary>In which order do the four steps of a round come, and what is lost otherwise?</summary>

Save `next`, turn the pointer, move `prev`, move `head`. When the pointer is turned before `next` is saved, the rest of the list is gone.

</details>

<details>
<summary>What do the two pointers mean at the start of each round?</summary>

`prev` is the head of the part already reversed, `head` that of the part not touched yet. At the end the second is empty, so `prev` is the answer.

</details>

<details>
<summary>Why does a recursive version fail on a long list in Python?</summary>

It goes one call deeper for each node, and Python stops at about 1,000. The loop has no such limit.

</details>
