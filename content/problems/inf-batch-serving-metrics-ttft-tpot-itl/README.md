---
name: inf-batch-serving-metrics-ttft-tpot-itl
title: Five numbers for a server
tags: [inference, serving, evaluation]
difficulty: Beginner
---

## Statement

How good is a server that writes text? A user notices two things: how long it takes until the first token appears, and whether the text then flows or stops again and again. The owner of the server looks at a third one: how many tokens it writes in all.

Averages hide what users complain about. If one of a hundred tokens comes after a pause of two seconds, the mean gap is hardly longer, and yet the text stops in every paragraph. So one looks at *percentiles*. The 99th percentile is the value that at least 99% of all values do not exceed.

Every request is a pair `(arrival, stamps)`: when it came, and the times in seconds at which its tokens were written. Write two functions.

- `percentile(values, q)`: sort the values, and return the smallest one for which at least `q` percent of all values are as small or smaller. `q` is a whole number from 1 to 100.
- `report(requests)` returns a dictionary with five numbers:

| key | |
| --- | --- |
| `"ttft_p50"`, `"ttft_p99"` | percentiles 50 and 99 of the *time to first token*, from the arrival to the first token, one value for each request |
| `"gap_p50"`, `"gap_p99"` | percentiles 50 and 99 of the gaps between neighboring tokens of the same request, for all requests together |
| `"throughput"` | all tokens, divided by the time from the first arrival to the last token |

### Example

Two requests. In the second one, the text stops for two seconds, while the server is busy with something else.

```python
steady = (0.0, [0.5, 0.6, 0.7, 0.8, 0.9])
stopped = (1.0, [1.25, 1.35, 3.35, 3.45, 4.0])
for key, value in report([steady, stopped]).items():
    print(key, round(value, 3))
```

```text output
ttft_p50 0.25
ttft_p99 0.5
gap_p50 0.1
gap_p99 2.0
throughput 2.5
```

### Rules

- There is at least one request, and each has at least one token. The requests can stand in any order, and the stamps of each are in order of time.
- If no request has more than one token, there are no gaps, and both of their percentiles are `None`.
- `percentile` returns one of the values, without anything in between. The values may come in any order and are not changed.

### Hints

<details>
<summary>Hint 1: which place in the sorted list?</summary>

Of 200 values, the 99th percentile has to have at least 198 values up to and including itself. So which place is it? And for 150 values, where 99% is 148.5?

</details>

<details>
<summary>Hint 2: the gaps</summary>

`zip(stamps, stamps[1:])` gives all pairs of neighbors. Between two different requests, there is no gap to be counted.

</details>

## Theory

### What moves these numbers

The time to the first token contains the waiting in the queue and [the prefill](inf-prefill-decode-bottleneck). It grows with the length of the prompt and with the load.

The gaps contain one step of decoding. Their long tail has another cause: if the server reads the prompt of a new request in between, all others wait for it. That is what [prefill in small pieces](inf-batch-chunked-prefill) is for.

The throughput grows with the number of requests that are served together, and the gaps grow with it. So the five numbers cannot all be good at once. A service promises limits for some of them, for instance 99% of all first tokens within a second, and buys as much throughput as these limits allow.

## Explanation

The place in the sorted list is $\lceil q n / 100 \rceil$, counted from 1. With whole numbers, `(q * n + 99) // 100` rounds up without floats. `np.percentile` does something else by default: it takes a value between two neighbors. For a tail with few values, this gives a number that nobody has ever measured. With `method="inverted_cdf"`, it follows the rule of this page.

Many tools report the *time per output token* as well, the mean of the gaps of one request. For the second request it is 0.69 seconds, a number that describes none of its gaps.

Percentiles cannot be averaged. The 99th percentile of two servers together is not the mean of their two numbers. One has to keep the values, or count them in fine classes.

## Afterwards

<details>
<summary>What does the 99th percentile of the waiting time say?</summary>

At least 99 of 100 requests waited no longer than this.

</details>

<details>
<summary>Why does one look at the 99th percentile of the gaps between tokens, and not at their mean?</summary>

A few long pauses hardly change the mean, but every user sees them.

</details>

<details>
<summary>What is part of the time to the first token?</summary>

The waiting until the request gets its turn, and the pass over the whole prompt.

</details>
