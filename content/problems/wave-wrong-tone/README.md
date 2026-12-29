---
name: wave-wrong-tone
title: Wheels that turn backward, tones that were never played (aliasing)
tags: [fourier, sampling, signals]
difficulty: Intermediate
---

## Statement

In a film the wheels of a carriage often turn slowly backward, although it drives forward. The camera takes 24 pictures per second, and between two of them it is blind. A microphone has the same problem: it notes a number 44,100 times per second, and a tone that is too high comes back as a lower one that nobody has played. How high may a tone be, so that nothing goes wrong? And if it is low enough, do the numbers tell everything that happened between them?

Write three functions.

- `heard(f, rate)` gets a wave $\cos(2\pi f t)$ with $f$ turns per second, measured `rate` times per second at $t = \frac{n}{\text{rate}}$. It returns the lowest frequency that gives exactly the same measurements.
- `seen(turns, spokes, pictures)` gets a wheel that makes `turns` turns per second and has a number of spokes that all look the same, filmed with `pictures` per second. It returns the speed that one believes to see: the slowest one that fits to the pictures, positive for forward and negative for backward.
- `between(samples, t)` gets the measurements $x_0, \dots, x_{N-1}$ of one period, with an odd $N$. The signal is a sum of waves that make at most $\frac{N-1}{2}$ full turns in the period. The function returns its value at the time $t$, where measurement number $n$ was taken at $t = n$.

### Example

A tone of 30,000 turns per second at 44,100 measurements. A wheel with 12 spokes at 1.9 turns per second. Then five measurements of a wave, and its value half way between two of them.

```python
from fractions import Fraction
import math
print(heard(30000, 44100), heard(440, 44100), heard(44100, 44100))
print(seen(Fraction(19, 10), 12, 24), seen(Fraction(3, 10), 12, 24))
def wave(t):
    return 2 + math.cos(2 * math.pi * t / 5) - 3 * math.sin(4 * math.pi * t / 5)
print(round(between([wave(n) for n in range(5)], 1.5), 9), round(wave(1.5), 9))
```

```text output
14100 440 0
-1/10 3/10
3.454338763 3.454338763
```

### Rules

- `f`, `turns`, `rate` and `pictures` are of the type `int` or `Fraction`, and the results of `heard` and `seen` are exact. `f` is at least 0, and `turns` can be negative.
- The result of `heard` lies between 0 and $\frac{\text{rate}}{2}$, both included.
- If a wheel moves by exactly half the distance of two spokes from picture to picture, both directions fit equally well. Then `seen` returns the positive speed.
- `between` works for every real `t`, also outside of the period, where the signal repeats. The error is at most $10^{-9}$ for up to 101 measurements with values up to 10.

### Hints

<details>
<summary>Hint 1: which waves look the same?</summary>

Measured at $t = \frac{n}{r}$, what is the difference between $\cos(2\pi f t)$ and $\cos(2\pi (f + r) t)$? And between $\cos(2\pi f t)$ and $\cos(-2\pi f t)$?

</details>

<details>
<summary>Hint 2: the wheel</summary>

A wheel with 12 equal spokes looks as before after a twelfth of a turn. So you know its position from picture to picture only up to multiples of $\frac{1}{12}$.

</details>

<details>
<summary>Hint 3: which waves are in the measurements?</summary>

For each number of turns $k$ from 0 to $\frac{N-1}{2}$, find the height of the cosine and of the sine, as for [the notes in a chord](math-fourier-series-transforms). Then add the waves up at the time $t$.

</details>

## Theory

### Waves that cannot be told apart

Let $r$ be the rate. At $t = \frac{n}{r}$ and for every whole number $j$,

$$\cos\left(2\pi (f + j r) \frac{n}{r}\right) = \cos\left(2\pi f \frac{n}{r} + 2\pi j n\right) = \cos\left(2\pi f \frac{n}{r}\right)$$

because $jn$ is a whole number of turns. So $f$ and $f + jr$ give the same numbers. As the cosine is symmetric, $-f$ does too. All frequencies $\pm f + jr$ are *aliases* of each other. Among them there is always one between 0 and $\frac{r}{2}$: take the remainder of $f$ modulo $r$, and if it is above $\frac{r}{2}$, take $r$ minus the remainder.

A wheel has a direction, and so the sign counts. With $m$ spokes, the speeds $v$ and $v + \frac{j r}{m}$ look the same. One sees the one that is closest to 0.

### Below the half, nothing is lost

Now let the signal contain only waves with at most $m = \frac{N-1}{2}$ turns in $N$ measurements:

$$x(t) = a_0 + \sum_{k=1}^{m} \left( a_k \cos\frac{2\pi k t}{N} + b_k \sin\frac{2\pi k t}{N} \right)$$

These are $2m + 1 = N$ unknown numbers, and there are $N$ measurements. The waves with different $k$, and sine and cosine, are orthogonal on the points $0, \dots, N - 1$. So each unknown is found with one sum, for example $a_k = \frac{2}{N} \sum_n x_n \cos\frac{2\pi k n}{N}$. Put these into $x(t)$ and collect what belongs to $x_n$:

$$x(t) = \frac{1}{N} \sum_{n=0}^{N-1} x_n \left( 1 + 2 \sum_{k=1}^{m} \cos\frac{2\pi k (t - n)}{N} \right)$$

So the measurements determine the signal at every time in between, exactly. This is the sampling theorem for periodic signals.

## Explanation

The tone with 30,000 turns comes back as 14,100, which everybody can hear, although nobody can hear the first one. Once the numbers are written down, it is too late: there is no difference left between the two. That is why every device has a filter in front of the measurement that removes everything above half of the rate. Music on a disc has 44,100 measurements per second because people hear up to about 20,000 turns, and the rest is room for the filter.

The wheel with 12 spokes moves by $\frac{1.9}{24}$ of a turn from picture to picture. That is $0.95$ of the distance between two spokes, so it seems to have moved back by $0.05$ of this distance. One sees $-0.1$ turns per second.

The theorem in its general form is connected with the names of Harry Nyquist, Claude Shannon and Vladimir Kotelnikov, from the years 1928 to 1949.

## Afterwards

<details>
<summary>Which frequencies give the same measurements as f, at the rate r?</summary>

All of the form ±f + j·r with a whole number j.

</details>

<details>
<summary>How often does one have to measure a signal to lose nothing?</summary>

More than twice as often as its highest frequency.

</details>

<details>
<summary>Why does a filter have to come before the measurement and not after it?</summary>

After it, the wrong low tone and a real tone of the same height are the same numbers. No computation can tell them apart.

</details>
