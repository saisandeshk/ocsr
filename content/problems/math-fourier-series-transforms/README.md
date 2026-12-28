---
name: math-fourier-series-transforms
title: Which notes are in this chord?
tags: [math, fourier, signals]
difficulty: Intermediate
---

## Statement

A microphone writes down 8000 numbers per second. Somebody plays three notes at once, and all you get is one jagged line. Yet the notes can be told from it. For each frequency, compare the line with a wave of that frequency. If the note is not in it, the products of both cancel, and the sum is nearly zero.

One does not know at which point of its swing a note begins, so one compares with a cosine *and* a sine. For $N$ numbers $x_0, \dots, x_{N-1}$ and a wave that makes $k$ full turns within them,

$$a = \frac{2}{N} \sum_{n=0}^{N-1} x_n \cos\frac{2\pi k n}{N}, \qquad b = \frac{2}{N} \sum_{n=0}^{N-1} x_n \sin\frac{2\pi k n}{N}, \qquad \text{strength} = \sqrt{a^2 + b^2}$$

If the signal holds this wave with the height $h$, the strength is $h$, wherever it begins.

Write two functions. `signal` is $(N,)$.

`strength(signal, turns)` returns the strength for `turns` full turns, as a `float`.

`notes(signal, rate, count)` returns the frequencies of the `count` strongest waves in turns per second, as a list of `float` from low to high. `rate` says how many numbers were measured per second. Look at all whole $k$ with $0 < k < N/2$.

### Example

A tenth of a second of a chord, with noise. The three notes come out, though one is only half as loud.

```python
rng = np.random.default_rng(0)
t = np.arange(800) / 8000
signal = np.sin(2 * np.pi * 440 * t + 1) + np.cos(2 * np.pi * 550 * t)
signal += 0.5 * np.sin(2 * np.pi * 660 * t) + 0.3 * rng.normal(size=800)
print(notes(signal, 8000, 3))
print([round(strength(signal, k), 2) for k in (43, 44, 45, 55, 66)])
```

```text output
[440.0, 550.0, 660.0]
[0.03, 1.01, 0.03, 0.98, 0.51]
```

### Rules

- Use nothing from `np.fft`.
- In the tests, the notes make a whole number of turns within the signal, and no two of the strongest are equally strong.
- `signal` may hold whole numbers, and is not changed.

### Hints

<details>
<summary>Hint 1: from turns to frequency</summary>

The signal lasts $N / \text{rate}$ seconds. How many turns per second does a wave make that turns $k$ times in this time?

</details>

<details>
<summary>Hint 2: all frequencies</summary>

Calling the first function for each $k$ is fast enough here. How do you get the positions of the largest entries?

</details>

## Theory

### Why the other waves vanish

The product of two waves is a sum of two other waves, one with the difference and one with the sum of their turns:

$$\cos(\alpha) \cos(\beta) = \tfrac{1}{2} \cos(\alpha - \beta) + \tfrac{1}{2} \cos(\alpha + \beta)$$

A wave with a whole number of turns, other than 0, adds up to zero: it is as much above as below. So if $k \ne j$, both parts vanish. If $k = j$, the first part is $\cos(0) = 1$ at every point, and the sum is $\frac{N}{2}$. That is where the factor $\frac{2}{N}$ comes from.

In other words, the waves with different $k$ are vectors at right angles to each other. The transform writes the signal in this basis, and $a$ and $b$ are the lengths of its shadows.

### Why cosine and sine together

A wave that begins later is $h \cos(\alpha - \varphi) = h \cos\varphi \cos\alpha + h \sin\varphi \sin\alpha$. So $a = h \cos\varphi$ and $b = h \sin\varphi$, and $\sqrt{a^2 + b^2} = h$ for every $\varphi$.

## Explanation

Computing all $k$ in this way takes about $N^2$ multiplications. The *fast Fourier transform* gets the same numbers with about $N \log N$, because the waves repeat each other. For a million numbers, that is the difference between hours and a fraction of a second. `np.fft.rfft` returns complex numbers whose size is $\frac{N}{2}$ times the strength.

A longer signal tells close notes apart: a tenth of a second has a step of 10 turns per second, a full second of 1. If a note does not fit a whole number of times, it leaks into the neighbors, and one fades the signal out at both ends to lessen this.

Above half of the measuring rate, waves cannot be told from slower ones: a wheel in a film seems to turn backward. That is the reason for $k < N / 2$. Music is stored with 44,100 numbers per second, for ears that hear up to 20,000.

Speech recognition does not read the jagged line. It gets such strengths for short pieces, one after the other, as a picture.

## Afterwards

<details>
<summary>How do you find out whether a wave of a given frequency is in a signal?</summary>

Multiply the signal with a cosine and a sine of this frequency, and add up. If it is not in there, both sums are close to 0.

</details>

<details>
<summary>Why does one need the sine beside the cosine?</summary>

One does not know where the wave begins. A wave that starts a quarter turn later gives 0 with the cosine.

</details>

<details>
<summary>Which is the highest frequency that 8000 numbers per second can show?</summary>

Just below 4000 turns per second, half of the rate.

</details>
