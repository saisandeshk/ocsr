<details>
<summary>You reverse the second half of a list and compare it with the first. What happens to the middle node of an odd length?</summary>

It belongs to the reversed half, and the first half still points to it, so it is compared with itself. The loop runs as long as the reversed half has nodes.

</details>

<details>
<summary>The caller wants the list back as it was. What do you add?</summary>

Reverse the second half once more, before every `return`, the early one included. A function that only asks a question should not leave traces, or it has to say so.

</details>
