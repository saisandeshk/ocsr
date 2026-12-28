---
name: research-wavenet-mu-law-encode
title: Fine steps for quiet sounds, coarse ones for loud (mu-law)
tags: [audio, quantization]
difficulty: Beginner
---

## Statement

A network that writes sound value by value has to choose each value from a list. CDs know 65,536 values, too many for a softmax. With 256 it would work. But if one spreads these evenly between $-1$ and 1, whispering disappears: it is so quiet that all of it falls on one or two values.

The ear hears *ratios*. A step from 0.01 to 0.02 is as large to it as one from 0.1 to 0.2. So telephones have been doing this for decades: stretch the quiet values, squeeze the loud ones, and only then cut into equal steps. With $\mu = 255$:

$$f(x) = \text{sign}(x)\, \frac{\ln(1 + \mu |x|)}{\ln(1 + \mu)}, \qquad f^{-1}(y) = \text{sign}(y)\, \frac{(1 + \mu)^{|y|} - 1}{\mu}$$

All four functions take arrays of any shape and return arrays of the same shape.

- `mu_law_encode(x, mu=255)` is $f$, from $[-1, 1]$ to $[-1, 1]$, and `mu_law_decode(y, mu=255)` is $f^{-1}$.
- `to_codes(x, mu=255)` turns sound into whole numbers from 0 to $\mu$: $\left\lfloor \frac{f(x) + 1}{2}\, \mu + 0.5 \right\rfloor$.
- `from_codes(codes, mu=255)` goes back: first to $y = 2 \cdot \text{code} / \mu - 1$, then through $f^{-1}$.

### Example

A tone, once loud and once a hundred times quieter, in 256 values each. How much stronger is the tone than the error, in decibels? 0 means that the error is as loud as the tone.

```python
def decibels(x, again):
    return 10 * np.log10(np.mean(x**2) / np.mean((x - again) ** 2))

def even_steps(x):
    return 2 * np.floor((x + 1) / 2 * 255 + 0.5) / 255 - 1

print(to_codes(np.array([-1.0, -0.01, 0.0, 0.01, 0.1, 1.0])))
t = np.arange(16_000) / 16_000
for loud in (0.8, 0.008):
    x = loud * np.sin(2 * np.pi * 440 * t)
    print(f"{loud}: even steps {decibels(x, even_steps(x)):5.1f} dB,",
          f"mu-law {decibels(x, from_codes(to_codes(x))):5.1f} dB")
```

```text output
[  0  98 128 157 203 255]
0.8: even steps  47.9 dB, mu-law  38.2 dB
0.008: even steps   6.5 dB, mu-law  34.3 dB
```

### Rules

- `to_codes` returns an array of whole numbers. The largest code is $\mu$, not $\mu + 1$.
- All inputs lie within their ranges. $\mu$ may be any number above 0, and for the codes it is a whole one.
- `encode` and `decode` undo each other exactly, up to rounding, also for values as small as $10^{-12}$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the sign by itself</summary>

`np.sign` and `np.abs` take a number apart into its direction and its size. The formula only works on the size.

</details>

<details>
<summary>Hint 2: very small numbers</summary>

$1 + 255 \cdot 10^{-12}$ has lost most of the digits of the small number. NumPy has a function for $\ln(1 + z)$ that does not add the 1 first. And one for $e^z - 1$.

</details>

## Theory

### Where the steps go

The codes are evenly spaced in $y$. How far apart are they in $x$? The slope of $f^{-1}$ says it:

$$\frac{dx}{dy} = \frac{\ln(1 + \mu)}{\mu} (1 + \mu)^{|y|} = \frac{\ln(1 + \mu)}{\mu} \left( 1 + \mu |x| \right)$$

For $|x|$ well above $1/\mu$, the step is in proportion to $x$ itself. So the *relative* error is about the same for a loud and for a less loud tone. Below $1/\mu$, it is an ordinary even grid with very fine steps: 46 times finer than even steps would be, while the steps near 1 are 5.6 times coarser.

### Which bits are saved

Even steps with the fineness of the quiet region would need $256 \cdot 46 \approx 11{,}800$ values, about 14 bits. The mu-law gets by with 8.

## Explanation

`np.log1p` and `np.expm1` keep the digits of small numbers. With the plain formula, a value of $10^{-12}$ comes back with an error in the seventh digit, and one of $10^{-18}$ as 0. For sound that is of no importance. For the habit it is.

Silence is not hit exactly. There are 256 codes, an even number, and they lie in pairs around 0. The code 128 stands for $+0.00009$.

WaveNet predicts one of the 256 codes with [a softmax](dl-activation-softmax). This has an advantage over predicting a number: a softmax can say "either high or low, but not in between", and [a single number cannot](dl-losses-mixture-density-network). The network does not know that code 100 and code 101 are neighbors, and has to learn it.

The same thought, fine steps where most values are, is behind [the sixteen numbers for a bell curve](lm-nf4-normalfloat) with which weights are stored in 4 bits.

## Afterwards

<details>
<summary>Why is sound not cut into 256 even steps?</summary>

Quiet sounds would fall on one or two of them and be lost. The ear hears ratios, so quiet values need finer steps than loud ones.

</details>

<details>
<summary>What does the mu-law do before the values are cut into steps?</summary>

It takes about the logarithm of their size. Small values are stretched, large ones squeezed.

</details>

<details>
<summary>Why does WaveNet predict one of 256 codes and not the value itself?</summary>

A softmax over codes can express any distribution, also one with two peaks. A single predicted number is only the mean.

</details>
