---
name: data-science-pandas-assemble-monthly-report
title: The month in which nothing was sold (a monthly report)
tags: [pandas, time-series, reporting]
difficulty: Intermediate
---

## Statement

A shop groups its orders by month, and the report goes from May to July. In June nobody has ordered anything, so June has no rows, and what has no rows makes no group. The growth from May to July stands there as if it were that of one month. And the last line says that sales have fallen by 70 percent, on the tenth of the month.

Write `monthly(orders, until)`. `orders` is a table with the columns `date`, texts such as `"2026-05-17"`, and `amount`. `until` is the last day that the data cover, also a text. The result has one row for each month from the first order to the month of `until`, named `"2026-05"`, with these columns:

| column | what it holds |
| --- | --- |
| `orders` | the number of orders, 0 if there were none |
| `revenue` | the sum of their amounts, 0 if there were none |
| `complete` | whether the month is over, so that `until` is its last day or later |
| `growth` | the revenue divided by that of the month before, minus 1 |

`growth` is `nan` where it has no meaning: in the first month, after a month without revenue, and in a month that is not complete.

### Example

```python
import pandas as pd

orders = pd.DataFrame({
    "date": ["2026-04-03", "2026-05-17", "2026-04-20", "2026-07-02", "2026-08-05"],
    "amount": [100.0, 250.0, 100.0, 300.0, 90.0]})
print(monthly(orders, "2026-08-10"))
by_month = orders.groupby(orders["date"].str[:7])["amount"].sum()
print(by_month.pct_change().round(2).tolist())
```

```text output
         orders  revenue  complete  growth
2026-04       2    200.0      True     NaN
2026-05       1    250.0      True    0.25
2026-06       0      0.0      True   -1.00
2026-07       1    300.0      True     NaN
2026-08       1     90.0     False     NaN
[nan, 0.25, 0.2, -0.7]
```

### Rules

- The orders can be in any order. None is later than `until`, and there is at least one.
- The rows are named with texts, in the order of time.
- The first month counts as complete if it is over, although the shop may have opened in the middle of it.
- `orders` is not changed.

### Hints

<details>
<summary>Hint 1: months that exist without orders</summary>

`pd.period_range(first, last, freq="M")` makes all months between two. `reindex` puts a result in their order, and `fill_value=0` fills the ones that are not there.

</details>

<details>
<summary>Hint 2: the month before</summary>

After the gaps are filled, `revenue.shift(1)` is the month before in the calendar. Before that, it is only the line above.

</details>

## Theory

### What did not happen leaves no row

A table of events has rows for what has happened. A question about time is also about what has not. Whenever a report is about days, months or shops, one first needs the list of all of them, from another source than the events. Then the events are put to it.

This holds for SQL in the same way: a `GROUP BY` knows only the groups that occur.

### A month that is not over

The last bar of nearly every chart of sales is too low, since the month has only begun. People see a crisis, and next month it is gone. So the unfinished month is either left out, or marked, or compared with the *same number of days* of the month before.

## Explanation

The second line that is printed shows the naive way. From May to July it says 0.2, a growth in one month that never took place. And its last number, -0.7, is the unfinished August.

After a month without revenue, a growth cannot be given: one would divide by 0. pandas would say `inf`, and one such value spoils the mean of the column.

Comparing with the month before has another weakness. December is always better than November in a toy shop. For such a shop, the same month of the year before says more. For that the filled gaps are needed as well: `shift(12)` is only a year if no month is missing.

## Afterwards

<details>
<summary>Why are months without sales missing in a report made with a group-by?</summary>

A group exists only if there are rows for it. The list of all months has to come from the calendar.

</details>

<details>
<summary>What is wrong with the last bar in most charts of monthly sales?</summary>

The month is not over. It should be left out or marked, and not be compared with a whole month.

</details>
