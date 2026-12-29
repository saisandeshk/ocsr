---
name: net-slow-start
title: Ten times the bandwidth, and the page is no faster (slow start)
tags: [networking, performance, estimation]
difficulty: Beginner
---

## Statement

You pay for a line that is ten times as fast, and web pages open as slowly as before. Most files on the web are small, and for a small file the bandwidth does not matter. What counts is how often something has to go there and back. One can calculate this in advance, and then one knows whether a faster line helps, or a server that is nearer.

A connection does not know how much the network can take. So the sender begins with a small amount and waits for the confirmation, which arrives after one round trip. If all went well, it sends twice as much in the next round, and so on. This is called *slow start*. It ends when the amount for one round is as much as fits on the line during a round trip. From then on, the confirmations come so quickly that the sender never has to stop.

Sizes are in bytes, times in seconds, and `bandwidth` is in bytes per second. `rtt` is the time for one round trip.

Write two functions.

- `in_flight(rtt, bandwidth)` returns the number of bytes that are on the way at the same time if the line is full.
- `load_time(size, rtt, bandwidth, first=14600, trips=0)` returns the time from the click until the last byte has arrived. It consists of
    1. `trips` round trips in which the connection is set up;
    2. one round trip for the request and the first byte of the answer;
    3. one more round trip for each round of slow start that is not the last one. The first round has `first` bytes, each further one twice as many as the one before. Slow start ends with the round that is enough for the rest of the file, or that has at least `in_flight` bytes;
    4. the time in which the line passes on the rest of the file, everything that was not sent in the rounds of step 3.

### Example

The same files on lines with 100 and with 1,000 megabits per second. The server is either in the same country or on the other side of the ocean.

```python
fast, faster = 100e6 / 8, 1000e6 / 8
lines = (0.02, fast), (0.02, faster), (0.1, fast), (0.1, faster)
for size in (10_000, 100_000, 1_000_000, 100_000_000):
    times = [load_time(size, rtt, band, trips=2) for rtt, band in lines]
    print(f"{size:>11,}", *(f"{t:7.3f}" for t in times))
print(in_flight(0.1, faster))
```

```text output
     10,000   0.061   0.060   0.301   0.300
    100,000   0.104   0.100   0.504   0.500
  1,000,000   0.204   0.181   0.906   0.901
100,000,000   8.124   0.990   8.852   1.981
12500000.0
```

The first two columns belong to the near server, the last two to the far one. For 100 kilobytes over the ocean, ten times the bandwidth saves one percent of the time. The near server is five times as fast.

### Rules

- `size` is at least 1. A file that fits exactly into a round needs no further one.
- Whoever sets up a connection with TCP needs one round trip, and TLS 1.3 needs a second one. That is why `trips` is 2 in the example.
- Nothing gets lost, and the server answers at once.

### Hints

<details>
<summary>Hint 1: a loop over rounds</summary>

Keep two numbers: what is left of the file, and how much may be sent in this round. As long as the round is neither the last one nor large enough to fill the line, subtract, double, and add one round trip.

</details>

## Theory

### How many round trips?

After $k$ rounds, $w + 2w + 4w + \dots = (2^k - 1)\, w$ bytes have been sent, where $w$ is the first amount. For a file of the size $S$, this gives

$$
k = \left\lceil \log_2 \left( \frac{S}{w} + 1 \right) \right\rceil
$$

The number of rounds grows with the *logarithm* of the size. A hundred kilobytes need 3 rounds and a megabyte 7, as long as the line is not full.

### When does the bandwidth begin to matter?

A line with the bandwidth $B$ and the round trip $R$ holds $B \cdot R$ bytes, the *bandwidth-delay product*. For 1,000 megabits per second and 100 milliseconds this is 12.5 megabytes. As long as the rounds are smaller than that, the line is empty most of the time, and nothing would change if it were wider. So a file has to be larger than about $B \cdot R$ before one notices the bandwidth. The faster and the longer the line, the larger the files that do not profit from it.

## Explanation

The time for a small file is a number of round trips, and nothing else. That is why most ways to make pages faster save trips. Servers are placed near the users, so that each trip is shorter. A connection is kept open and used again, which saves the two trips at the beginning, and also the slow start, since the connection remembers how much it may send. TLS 1.3 needs one trip where TLS 1.2 needed two. HTTP/3 sets up both at once in a single trip.

The first amount, ten packets of 1,460 bytes, has been in use since about 2011. Before that it was two to four. Google had measured that ten make pages about a tenth faster on average. It is the reason for an old piece of advice: whatever is needed to show the top of the page should fit into 14 kilobytes.

The model is generous. In a real network, packets get lost, and the sender takes this as a sign that it has sent too much. It goes down to a part of the amount and grows again slowly. On a bad line, the rule that is needed is a different one, and the round trip stands in it as well.

## Afterwards

<details>
<summary>Why does a small file not load faster on a line with more bandwidth?</summary>

Its time consists of round trips: the setup, the request, and a few rounds in which the sender slowly sends more. The line is empty most of this time.

</details>

<details>
<summary>What is the bandwidth-delay product?</summary>

Bandwidth times round trip, the number of bytes that are on the way at the same time if the line is full. If the sender may have fewer bytes on the way, it cannot use the line fully.

</details>

<details>
<summary>Name three ways to make small files arrive earlier.</summary>

Put the server nearer to the users, use a connection again in place of a new one, and take a protocol that needs fewer trips for the setup.

</details>
