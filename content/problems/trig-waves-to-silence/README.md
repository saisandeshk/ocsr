---
name: trig-waves-to-silence
title: Two sounds that make silence (adding waves of one frequency)
tags: [trigonometry, waves, signals]
difficulty: Intermediate
---

## Statement

Headphones against noise have a microphone on the outside. They play the same sound once more, upside down, and the two cancel. That works well for the hum of an engine, and badly for a voice. The reason is a delay of some millionths of a second, and trigonometry says exactly how much it spoils.

Waves of one frequency have a remarkable property: their sum is again such a wave, with another height and another start,

$$\sum_i a_i \sin(x + \varphi_i) = A \sin(x + \varphi)$$

Write three functions.

- `combine(waves)` takes a list of pairs $(a_i, \varphi_i)$ and returns the pair $(A, \varphi)$ as floats, with $A \ge 0$ and $-\pi \le \varphi \le \pi$.
- `leftover(frequency, delay)` returns the height of the wave that is left when a tone $\sin(2\pi f t)$ meets its opposite, which comes too late: $-\sin(2\pi f (t - d))$. The frequency $f$ is in hertz (waves per second), the delay $d$ in seconds.
- `helps_below(delay)` returns the frequency up to which the headphones make a tone quieter. From there on it is louder than without them, at least at first.

### Example

First two waves, a quarter turn apart. Then headphones with a delay of 50 millionths of a second. Without them, the height would be 1.

```python
height, start = combine([(3, 0), (4, 3.141592653589793 / 2)])
print(round(height, 6), round(start, 6))
for f in (100, 1000, 3000, 5000, 10_000):
    print(f"{f:6} Hz: {leftover(f, 50e-6):.3f}")
print(round(helps_below(50e-6), 3))
```

```text output
5.0 0.927295
   100 Hz: 0.031
  1000 Hz: 0.313
  3000 Hz: 0.908
  5000 Hz: 1.414
 10000 Hz: 2.000
3333.333
```

### Rules

- The angles are in radians. The $a_i$ may be negative, and the list may be empty. Then the height is 0.
- If the height is 0 up to rounding, any start is accepted.
- `frequency` and `delay` are larger than 0. `leftover` is never negative.
- `helps_below` returns the smallest frequency for which the leftover has the height 1.
- Results are compared with a tolerance of $10^{-9}$, relative for `helps_below`.

### Hints

<details>
<summary>Hint 1: take the wave apart</summary>

$\sin(x + \varphi) = \cos\varphi \cdot \sin x + \sin\varphi \cdot \cos x$. If you do this with all waves, how many different functions of $x$ are left?

</details>

<details>
<summary>Hint 2: arrows</summary>

A wave with height $a$ and start $\varphi$ belongs to the arrow with length $a$ and direction $\varphi$. What do you do with the arrows when the waves are added?

</details>

<details>
<summary>Hint 3: the leftover</summary>

This is the sum of two waves with the heights 1 and $-1$. What is the start of the second one? For `helps_below`, draw the two arrows: for which angle between them does the third side of the triangle have the length 1 as well?

</details>

## Theory

### Waves are arrows

By the addition formula,

$$a \sin(x + \varphi) = (a \cos\varphi) \sin x + (a \sin\varphi) \cos x$$

So a wave is fixed by two numbers, and these are the coordinates of an arrow with length $a$ and direction $\varphi$. To add waves, one adds the coordinates $u = \sum a_i \cos\varphi_i$ and $v = \sum a_i \sin \varphi_i$. The sum $u \sin x + v \cos x$ is the wave that belongs to the arrow $(u, v)$. Its height is $\sqrt{u^2 + v^2}$ and its start is the direction of the arrow.

This holds only because the frequencies are equal. With two frequencies, the arrows turn at different speeds, and the sum becomes louder and quieter all the time.

### What the delay leaves

The late wave is $-\sin(2\pi f t - \theta)$ with $\theta = 2\pi f d$. The difference of two sines is a product,

$$\sin x - \sin(x - \theta) = 2 \sin\frac{\theta}{2}\, \cos\left(x - \frac{\theta}{2}\right)$$

so the height is $2 \left|\sin(\pi f d)\right|$. For low tones this is about $2\pi f d$, small. It reaches 1 when $\sin(\pi f d) = \frac12$, that is $\pi f d = \frac{\pi}{6}$:

$$f = \frac{1}{6 d}$$

And for $f = \frac{1}{2d}$ the height is 2. The late wave has been turned upside down once more by its delay, and the two add up.

## Explanation

`combine` adds the arrows, and `math.hypot` and `math.atan2` turn the result back into length and direction. `atan2` gets both coordinates, so it knows in which quarter the arrow lies. The arctangent of $\frac{v}{u}$ cannot tell an arrow from its opposite.

A delay of 50 millionths of a second is what sound needs for 17 millimeters. Good headphones are faster, since the noise also takes its time from the microphone to the ear. High tones are kept out by the padding, and not by calculation.

The same formula decides where in a hall one hears badly, how antennas send in one direction only, and why oil on water shows colors: there, one of two waves of light has gone the longer way.

The arrows are often written as one number, $a e^{i\varphi}$. Engineers call it a phasor.

## Afterwards

<details>
<summary>What is the sum of two sine waves with the same frequency?</summary>

A sine wave with this frequency. Its height and start come from adding two arrows.

</details>

<details>
<summary>Up to which frequency does canceling with a delay d help?</summary>

Up to f = 1/(6d). There the leftover 2 sin(πfd) is as high as the tone itself.

</details>

<details>
<summary>Why atan2(v, u) and not atan(v / u)?</summary>

The quotient is the same for (u, v) and (−u, −v), so the direction would be right only in half of the cases. And u may be 0.

</details>
