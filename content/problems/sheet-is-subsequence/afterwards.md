<details>
<summary>You look for `s` within `t` and always take the first letter that fits. Why can waiting for a later one never help?</summary>

Whatever fits behind the later letter also stands behind the earlier one. So the early choice leaves at least as much of `t`.

</details>

<details>
<summary>One long text `t` stays the same, and very many short words are asked. How do you avoid reading `t` each time?</summary>

Note for every letter the sorted list of its positions. For each letter of a word, a binary search finds the first position behind the last one used. The cost then depends on the word and hardly on `t`.

</details>
