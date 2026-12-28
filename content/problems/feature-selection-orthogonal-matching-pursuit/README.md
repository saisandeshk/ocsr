---
name: feature-selection-orthogonal-matching-pursuit
title: 256 unknown numbers from 40 measurements (matching pursuit)
tags: [feature-selection, sparse, linear-algebra]
difficulty: Advanced
---

## Statement

With 40 equations, one cannot find 256 unknown numbers. Unless one knows that nearly all of them are 0, and only does not know *which* are not. Then it works, and it has changed how pictures are taken in magnetic resonance scanners: fewer measurements, a shorter time in the tube.

We look for an $x$ with at most $k$ entries that are not 0 and $Dx \approx y$. The columns of $D$ are called *atoms*. *Orthogonal matching pursuit* finds one atom after the other:

1. Take the atom that points the most in the direction of what is left: the largest $\lvert d_j \cdot r \rvert$. At first, $r = y$.
2. Fit $y$ anew with *all* atoms chosen so far, by least squares.
3. $r$ is what this fit leaves unexplained. Go on with 1, until $k$ atoms are chosen.

Write `omp(D, y, k)`. `D` is $(n, d)$ with columns of length 1, and `y` is $(n,)$. Return $x$, $(d,)$, with the coefficients of the last fit at the places of the chosen atoms and 0 elsewhere.

### Example

Five of 256 numbers are not 0. In how many of 50 tries are all five found, with their exact values?

```python
rng = np.random.default_rng(0)
for n in (10, 20, 30, 40, 60):
    found = 0
    for _ in range(50):
        D = rng.normal(size=(n, 256))
        D = D / np.linalg.norm(D, axis=0)
        x = np.zeros(256)
        places, signs = rng.choice(256, 5, replace=False), rng.choice([-1, 1], 5)
        x[places] = signs * rng.uniform(1, 2, 5)
        found += np.allclose(omp(D, D @ x, 5), x)
    print(n, "measurements:", found, "of 50")
```

```text output
10 measurements: 0 of 50
20 measurements: 6 of 50
30 measurements: 36 of 50
40 measurements: 46 of 50
60 measurements: 49 of 50
```

### Rules

- An atom is chosen at most once. Of several that point equally well, the one with the smallest number is taken.
- If nothing is left before $k$ atoms are chosen, that is if the length of $r$ is at most $10^{-10}$ times that of $y$, stop earlier.
- $0 \le k \le n$. With $k = 0$, or if `y` is zero, the result is zero.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: all atoms at once</summary>

`D.T @ r` has one number for each atom. Why the absolute value?

</details>

<details>
<summary>Hint 2: put it back in its place</summary>

`np.linalg.lstsq(D[:, chosen], y, rcond=None)[0]` has as many numbers as there are chosen atoms. With a list of indices, `x[chosen] = ...` puts each one where it belongs.

</details>

## Theory

### Why no atom comes twice

After a least-squares fit, what is left stands at a right angle to every atom of the fit. Otherwise one could improve the fit by moving in the direction of this atom. So $d_j \cdot r = 0$ for all chosen atoms, and none of them is the best match again. This is where "orthogonal" comes from.

In the older *matching pursuit*, step 2 is missing: only the new atom gets a coefficient, and the old ones are kept. Then the new atom disturbs the fit of the others, and the same ones have to be chosen again and again.

### When it works

The first choice is right if the atoms are not too similar to each other. The match of the right atom is about the size of its coefficient. A wrong atom collects a little from each of the $k$ true ones. In $n$ dimensions, two random directions have a dot product of about $1/\sqrt{n}$, so the wrong ones reach about $\sqrt{k/n}$, and the largest of 256 a few times that. The number of measurements needed grows like $k \ln d$: twice as many unknown numbers cost only a few more measurements.

## Explanation

The change from "never" to "always" is steep: 10 measurements are useless, 60 are enough in every case. Between them, a wrong atom gets in now and then, and it is never given back.

The columns have to have length 1. A long column has a large dot product with everything, and would be chosen for its length and not for its direction. `OrthogonalMatchingPursuit` in scikit-learn leaves this to you.

Compared with [forward selection](feature-selection-forward-selection), which fits once for each candidate, this method fits once for each step, and is $d$ times faster. The choice is not the same: forward selection asks which atom leaves the smallest rest *after* the new fit.

The second way to the same goal is a penalty on the sum of the absolute values, as in [sparse coding](feature-selection-ista-sparse-coding). It needs no $k$, copes better with atoms that are alike, and takes longer.

## Afterwards

<details>
<summary>What makes it possible to find more unknown numbers than there are measurements?</summary>

Knowing that nearly all of them are 0. Then only a few have to be found, and their places.

</details>

<details>
<summary>Why does orthogonal matching pursuit never choose an atom twice?</summary>

After the new fit, what is left is at a right angle to all atoms in it, so their match is 0.

</details>

<details>
<summary>What must be done with the columns beforehand, and why?</summary>

They get the length 1. Otherwise a long column is chosen for its length.

</details>
