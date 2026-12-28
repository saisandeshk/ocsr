---
name: data-science-pandas-datetime-resample
title: The day with 23 hours (time zones and resampling)
tags: [pandas, time-series]
difficulty: Intermediate
---

## Statement

A meter counts the electricity of a house for each hour. In a report on days, one Sunday in March needs less than all others, and one in October needs more. Nobody was away, and nobody had guests. In March the clocks were set forward, and the day had 23 hours. In October it had 25.

The meter does it right: it writes down the time in UTC, which knows no summer time. The report has to be about local days, since people live in those.

Write `daily(readings, zone)`. `readings` is a series of numbers. Its index has the beginning of each hour in UTC, with the time zone. `zone` is a name such as `"Europe/Berlin"`. The result is a table with one row for each local day, from that of the first reading to that of the last, and three columns:

| column | what it holds |
| --- | --- |
| `total` | the sum of the readings of this day, 0 if there are none |
| `hours` | how many hours this day has in this zone, as a whole number |
| `per hour` | `total` divided by `hours` |

The index has the beginning of each local day, in the zone.

### Example

A house that needs exactly 1 kWh in each hour.

```python
import pandas as pd

hours = pd.date_range("2026-03-27 23:00", periods=95, freq="h", tz="UTC")
table = daily(pd.Series(1.0, index=hours), "Europe/Berlin")
print(table.set_index(table.index.strftime("%a %d %b")))
print(hours[24], "is", hours[24].tz_convert("Europe/Berlin"))
print(hours[26], "is", hours[26].tz_convert("Europe/Berlin"))
```

```text output
            total  hours  per hour
Sat 28 Mar   24.0     24       1.0
Sun 29 Mar   23.0     23       1.0
Mon 30 Mar   24.0     24       1.0
Tue 31 Mar   24.0     24       1.0
2026-03-28 23:00:00+00:00 is 2026-03-29 00:00:00+01:00
2026-03-29 01:00:00+00:00 is 2026-03-29 03:00:00+02:00
```

### Rules

- `hours` belongs to the calendar and not to the readings. A day on which the meter was broken for ten hours still has 24.
- The readings can be in any order, and hours can be missing. There is at least one reading.
- All zones in the tests change their clocks by whole hours, and none of them does so at midnight.

### Hints

<details>
<summary>Hint 1: first convert, then resample</summary>

`readings.tz_convert(zone)` keeps the moments and changes what they are called. After that, `resample("D")` cuts at local midnight.

</details>

<details>
<summary>Hint 2: how long is a day?</summary>

It lasts from its midnight to the next one. `index + pd.DateOffset(days=1)` is the next local midnight, however long that takes. `pd.Timedelta(days=1)` is always 24 hours.

</details>

## Theory

### A moment and its names

A moment is a point in time, the same for the whole world. "02:30" is a name that people in one place give it. On the last Sunday in March, no moment in Berlin has the name 02:30: after 01:59 comes 03:00. In October, two moments have it, an hour apart.

UTC gives every moment one name and never jumps. So the rule is: keep and calculate in UTC, and convert at the very end, for people. Local times without a zone that were written down in October cannot be put into order any more.

### Two lengths of a day

"The same time tomorrow" and "in 24 hours" are different things twice a year. A `DateOffset` counts in the calendar, a `Timedelta` in seconds. An alarm clock needs the first, a chemical reaction the second.

## Explanation

If one resamples in UTC, the days are cut in the wrong place. In winter, an hour of each day in Berlin goes to the day before, in India five and a half. The totals look plausible, since each day still has 24 hours. Only somebody who compares them with the bill notices it.

The column `per hour` is what one should compare or put into a forecast. In `total`, the model would learn that people save electricity in the last week of March.

A job that runs each day at 02:30 local time is skipped on one day of the year, and runs twice on another. So such jobs are planned in UTC, or at an hour at which the clocks do not change.

Zones change by law. A computer keeps their history in a database, which is updated several times a year. The number of hours of a day in ten years is a guess.

## Afterwards

<details>
<summary>In which time zone should measurements be stored, and why?</summary>

In UTC. It has one name for each moment and no jumps. Local times are ambiguous for an hour each autumn.

</details>

<details>
<summary>What is the difference between a DateOffset of one day and a Timedelta of one day?</summary>

The first leads to the same time on the next day in the calendar, and can take 23 or 25 hours. The second is always 24 hours.

</details>
