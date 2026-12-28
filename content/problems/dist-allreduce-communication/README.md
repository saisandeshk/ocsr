---
name: dist-allreduce-communication
title: Few large messages, or many small ones?
tags: [distributed, communication, performance]
difficulty: Intermediate
---

## Statement

A message between two graphics cards costs two things: a fixed time $\alpha$ to get it going, the *latency*, and a time for each byte, one over the *bandwidth* $\beta$. For $n$ bytes, that is

$$\alpha + \frac{n}{\beta}$$

Large messages are ruled by the second part, small ones by the first. So the best way to [add up something on all cards](dist-all-reduce) depends on how large it is. Two ways, for $P$ cards and $n$ bytes on each:

- The *ring*: $2(P - 1)$ steps, and in each of them, every card sends a piece of $\frac nP$ bytes.
- *Doubling*, for a $P$ that is a power of two: in step $k$, the cards form pairs at a distance of $2^k$, and both send the other one *everything* they have, $n$ bytes. After $\log_2 P$ steps, all have the sum.

Write

- `ring_seconds(P, n, latency, bandwidth)` and `doubling_seconds(P, n, latency, bandwidth)`: the time of each, a `float`. `doubling_seconds` raises a `ValueError` if $P$ is no power of two.
- `crossover(P, latency, bandwidth)`: the number of bytes at which both take the same time, a `float`. For $P = 2$, where the ring is never faster than doubling, return `math.inf`.
- `bundled_seconds(P, sizes, limit, latency, bandwidth)`: a network has hundreds of small gradients. Go through `sizes` in order and pack them into bundles: a new one begins when the next gradient would make the bundle larger than `limit` bytes. A single gradient above the limit is a bundle by itself. Each bundle is added up with whichever of the two ways is faster. Return the total time.

### Example

Eight cards that are connected with 100 GB per second and a latency of 10 microseconds.

```python
net = dict(latency=10e-6, bandwidth=100e9)
for n in (1e3, 1e6, 1e9):
    print(f"{n:.0e} bytes: ring {ring_seconds(8, n, **net) * 1e6:8.0f} µs, "
          f"doubling {doubling_seconds(8, n, **net) * 1e6:8.0f} µs")
print(f"equal at {crossover(8, **net) / 1e6:.2f} MB")
gradients = [4e4, 2e3] * 500
for limit in (1e3, 1e6, 25e6):
    total = bundled_seconds(8, gradients, limit, **net)
    print(f"bundles of {limit / 1e6:g} MB: {total * 1e3:.1f} ms")
```

```text output
1e+03 bytes: ring      140 µs, doubling       30 µs
1e+06 bytes: ring      158 µs, doubling       60 µs
1e+09 bytes: ring    17640 µs, doubling    30030 µs
equal at 8.80 MB
bundles of 0.001 MB: 30.6 ms
bundles of 1 MB: 1.3 ms
bundles of 25 MB: 0.5 ms
```

### Rules

- With a single card, both ways take 0 seconds. `crossover` and `bundled_seconds` get at least 2 cards.
- In `bundled_seconds`, $P$ is a power of two. `sizes` has at least one entry and is not changed.

### Hints

<details>
<summary>Hint 1: is it a power of two?</summary>

`P & (P - 1)` is 0 for powers of two. `P.bit_length() - 1` is the logarithm then, exactly and without a float.

</details>

<details>
<summary>Hint 2: where two lines meet</summary>

Both times are straight lines in $n$: a fixed part and a slope. Set them equal and solve for $n$. For which $P$ do they have the same slope?

</details>

## Theory

### Two lines

$$t_{\text{ring}} = 2(P - 1)\,\alpha + \frac{2(P - 1)}{P} \cdot \frac{n}{\beta} \qquad\qquad t_{\text{doubling}} = \log_2 P \cdot \left(\alpha + \frac n\beta\right)$$

The ring starts many messages, but sends each byte only about twice, however many cards there are. That cannot be beaten by any method: everything has to leave a card once and come in once. Doubling starts few messages and sends everything $\log_2 P$ times.

For 8 cards, the slopes are 1.75 and 3, and the fixed parts are $14\alpha$ and $3\alpha$. So small sums go by doubling, large ones by the ring.

### Why bundles

A network has a gradient for each of its matrices and vectors, and many of them are tiny. Sent one by one, the latency is paid a thousand times. Put together into bundles of some megabytes, it is paid a few times. Programs for training do this by themselves. In PyTorch, the bundles have 25 MB.

Larger is not always better. A bundle can only be sent when its last gradient is ready. With a few bundles, the first ones travel while the way back is still being [computed](dist-communication-overlap).

## Explanation

The model with two numbers is rough, and it is right often enough to choose with. It leaves out that messages can get into each other's way, and that cards in the same machine talk to each other ten times as fast as over the network. Real programs therefore add up within each machine first, and then between machines.

One can measure both numbers in a minute: send messages of growing size back and forth, draw time against size, and read the line.

## Afterwards

<details>
<summary>What two numbers describe the time of a message, and which one rules small messages?</summary>

The latency, a fixed time for each message, and the bandwidth, bytes per second. Small messages are ruled by the latency.

</details>

<details>
<summary>Why are many small gradients put together before they are added up over all cards?</summary>

Each separate sum pays the latency of all its steps. In a bundle, it is paid once.

</details>
