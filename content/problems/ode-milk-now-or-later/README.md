---
name: ode-milk-now-or-later
title: Milk now or later? (Newton's law of cooling)
tags: [differential equations, exponential function, modeling]
difficulty: Beginner
---

## Statement

Your coffee is too hot, and you will drink it in ten minutes. If you want it as hot as possible then, do you add the cold milk now or in ten minutes? One can argue for both. The equation behind it settles the question, and it also tells a doctor when a body began to cool.

The hotter something is compared with the room, the faster it cools: the temperature $T$ changes by $T' = -k\,(T - R)$ per minute, where $R$ is the temperature of the room and $k$ the cooling rate. Write four functions. All times are in minutes.

- `cool(start, room, rate, minutes)` returns the temperature after so many minutes.
- `cooling_rate(start, end, room, minutes)` returns $k$, if something cooled from `start` to `end` in this time.
- `minutes_until(start, goal, room, rate)` returns how long it takes to get from `start` to `goal`.
- `milk(coffee, milk, share, room, rate, minutes)` returns two temperatures of the drink after so many minutes: `(now, later)`, one if the milk is added at once, and one if it is added in the end. `share` is the part of the milk in the finished drink, for example 0.2.

### Example

Coffee of 90° in a room of 20°, with milk of 5° from the fridge. Then a body that had 32° at midnight and 30° an hour later, in a room of 20°. When did it have 37°?

```python
k = cooling_rate(90, 60, 20, 10)
print(round(k, 5), round(cool(90, 20, k, 20), 3))
print(round(minutes_until(90, 40, 20, k), 3))
now, later = milk(90, 5, 0.2, 20, k, 10)
print(round(now, 3), round(later, 3))
k = cooling_rate(32, 30, 20, 60)
print(round(minutes_until(37, 32, 20, k), 1), "minutes before midnight")
```

```text output
0.05596 42.857
22.386
50.286 49.0
114.6 minutes before midnight
```

### Rules

- When milk and coffee are mixed, the temperature is the weighted mean: `share` times that of the milk plus `1 - share` times that of the coffee.
- The milk waits in the fridge and keeps its temperature. The finished drink cools with the same rate as the coffee alone.
- `rate` is larger than 0. `start`, `end` and `goal` lie on the same side of the room temperature, and may lie below it: a cold drink gets warmer by the same law.
- Results are compared with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: look at the difference</summary>

Do not follow $T$ but $D = T - R$, the distance from the room temperature. What does the law say about $D'$? Which function is proportional to its own slope?

</details>

<details>
<summary>Hint 2: backward</summary>

If $D(t) = D_0\, e^{-kt}$ is known, both $k$ and $t$ follow from a quotient and a logarithm.

</details>

## Theory

### The solution

Let $D = T - R$. The room does not change, so $D' = T' = -k D$. The functions that are proportional to their own slope are the exponential ones, so

$$T(t) = R + (T_0 - R)\, e^{-kt}$$

There is no other solution: for any solution $D$, the derivative of $D(t)\,e^{kt}$ is $D' e^{kt} + k D e^{kt} = 0$. So this product is constant, and equal to its value at the start.

In equal times, the distance from the room temperature shrinks by equal factors. In the example it goes from 70 to 40 in ten minutes, so it is multiplied by $\frac47$. After ten more minutes it is $40 \cdot \frac47 = 22.9$.

### Now or later

Let $s$ be the share of the milk, $M$ its temperature, and $q = e^{-kt}$. Then

$$\text{now} = R + \big((1 - s)T_0 + sM - R\big)\,q, \qquad \text{later} = (1 - s)\big(R + (T_0 - R)\,q\big) + sM$$

Subtract, and everything with $T_0$ cancels:

$$\text{now} - \text{later} = s\,(R - M)(1 - q)$$

If the milk is colder than the room, this is positive: add it now. The reason is that milk in the cup is warmed by the room, while milk in the fridge is not. How hot the coffee is does not matter at all. With milk at room temperature it makes no difference, and with warm milk one should wait.

## Explanation

Three of the four functions are the same equation, solved for another letter. `milk` uses `cool` twice.

In a real cup, a full one cools more slowly than one with less in it, because it has more heat for nearly the same surface. That speaks for "now" as well. And very hot coffee loses heat by evaporation, for which the law does not hold.

A body does not begin to cool at once either, and doctors use tables with more details. But the principle is this one: two measurements give $k$, and then one computes backward.

The same equation describes a capacitor that is discharged, a drug that leaves the blood, and radioactive atoms. There one speaks of the half-life, the time in which the distance becomes half as large, $\frac{\ln 2}{k}$.

## Afterwards

<details>
<summary>What does Newton's law of cooling say?</summary>

The temperature changes in proportion to its distance from the room temperature. So this distance falls exponentially.

</details>

<details>
<summary>Something cools from 90° to 60° in ten minutes in a room of 20°. When will it have 20°?</summary>

Never exactly. The distance from 20° is multiplied by 4/7 every ten minutes, and it never becomes 0.

</details>

<details>
<summary>How do you show that y′ = −ky has no other solutions than multiples of e⁻ᵏᵗ?</summary>

Multiply a solution by eᵏᵗ. The derivative of the product is 0, so the product is constant.

</details>
