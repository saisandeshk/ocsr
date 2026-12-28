<details>
<summary>A search for the first day that is enough always ends on some day. Why does it need a check before it starts?</summary>

If even the last day is not enough, the search still ends there and returns it as if it were an answer. Here `m * k` flowers are needed, and with fewer of them the answer is -1.

</details>

<details>
<summary>The search tries days on which no flower blooms. Why does it still return a day on which one does?</summary>

What is possible changes only on a day with a new flower. The first day that is enough is such a day. You could therefore also search in the sorted list of different days.

</details>

<details>
<summary>How many bouquets of `k` neighbors does a run of open flowers give, and why may you cut them off greedily?</summary>

`run // k`. Taking `k` flowers as soon as they stand side by side leaves the most behind them. A closed flower sets the run back to 0.

</details>
