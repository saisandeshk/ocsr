---
name: opt-interior-point
title: Through the middle to the best corner (interior point method)
tags: [optimization, linear programming, duality]
difficulty: Mastery
---

## Statement

A bakery has 40 kilograms of flour and 27 hours in its oven. A tray of bread takes 5 kilograms and 2 hours and brings 19, a tray of cake takes 2 kilograms and 3 hours and brings 12. How many of each should it bake? Airlines, refineries and power grids ask the same question every day, with millions of unknowns. All of these are *linear programs*:

$$\text{maximize } c^\top x \quad \text{such that} \quad A x \le b$$

A best plan lies at a corner of the allowed region. There can be more corners than atoms in the universe, so nobody visits them all. The method here does not walk along the edge at all. It goes through the middle of the region, and gets there in a few dozen steps, however large the problem is.

And how do you know that a plan is the best? Give each constraint $i$ a *price* $\mu_i \ge 0$, such that $A^\top \mu = c$. Then for every allowed $x$

$$c^\top x = \mu^\top A x \le \mu^\top b$$

So $b^\top \mu$ is a bound that no plan can exceed. If a plan reaches it, the proof is complete. With the slack $s = b - Ax$, what is left over of each constraint, the best plan and the best prices are those with

$$A^\top \mu = c, \qquad A x + s = b, \qquad s_i\, \mu_i = 0 \text{ for all } i, \qquad s, \mu \ge 0$$

The method replaces the 0 on the right of $s_i \mu_i$ by a positive number, the *target*, takes a step of Newton's method toward the solution of these equations, lowers the target, and so on.

Write three functions. `A` is `(m, n)`, `b` is `(m,)` and `c` is `(n,)`.

- `gap(A, b, c, x, prices)` returns $b^\top \mu - c^\top x$, how far this plan can be from the best one at most. If the plan is not allowed or the prices are no proof, it returns infinity.
- `newton_step(A, b, c, x, s, prices, target)` returns `(dx, ds, dprices)`, such that $x + dx$, $s + ds$ and $\mu + d\mu$ fulfill the first two equations, and $s_i \mu_i + s_i\, d\mu_i + \mu_i\, ds_i = \text{target}$ for all $i$. These are the equations above without the product of the two small changes.
- `solve(A, b, c)` returns `(x, prices, steps)` for a best plan, where `steps` counts the calls of `newton_step`.

### Example

The bakery, with two more rows that say that nothing can be negative. The price of a kilogram is 3, and that of an hour is 2: this is what one more of it would bring. Then larger problems, and how many steps they take. (Yours may take a few more or less.)

```python
A = np.array([[5.0, 2.0], [2.0, 3.0], [-1.0, 0.0], [0.0, -1.0]])
b, c = np.array([40.0, 27.0, 0.0, 0.0]), np.array([19.0, 12.0])
x, prices, steps = solve(A, b, c)
print(x.round(5), prices.round(5) + 0.0, round(c @ x, 5))

rng = np.random.default_rng(0)
for n in (2, 20, 200):
    A = rng.normal(size=(3 * n, n))
    b = A @ rng.normal(size=n) + rng.uniform(0, 1, 3 * n)
    c = A.T @ rng.uniform(0, 1, 3 * n)
    print(n, "unknowns:", solve(A, b, c)[2], "steps")
```

```text output
[6. 5.] [3. 2. 0. 0.] 174.0
2 unknowns: 10 steps
20 unknowns: 15 steps
200 unknowns: 25 steps
```

### Rules

- In `gap`, a plan is allowed if $Ax \le b + 10^{-7}$ in each row. Prices are a proof if none is below $-10^{-7}$ and each entry of $A^\top \mu$ differs from $c$ by at most $10^{-7}$. The result is a `float`.
- `solve` ends when `gap` is at most $10^{-8} \cdot (1 + |c^\top x|)$. If it has not got there after 100 steps, it raises a `ValueError`. That happens if no plan is allowed, or if the plans have no bound.
- The columns of $A$ are linearly independent. The numbers in $A$, $b$ and $c$ are not larger than about 100.
- `steps` is at most 40 for each problem in the tests that has a solution. It does not have to agree with the numbers of others.
- $x = 0$ may not be allowed, and nobody tells you an allowed point. If several plans are best, any of them is right.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: three equations, one unknown at a time</summary>

From the second equation you get $ds$ if you know $dx$. From the third you get $d\mu$ if you know $ds$. Put both into the first one, and a system of $n$ equations for $dx$ is left. Its matrix is $A^\top D A$ with a diagonal matrix $D$. What stands on the diagonal?

</details>

<details>
<summary>Hint 2: never touch the wall</summary>

A full step can make a slack or a price negative. So go only a share of the way: for $s$ the largest one with $s + \alpha\, ds > 0$, times 0.99, and at most 1. Prices get a share of their own. $x$ moves together with $s$.

</details>

<details>
<summary>Hint 3: where to begin, and which target</summary>

Begin with $x = 0$, slacks that are at least 1, and all prices 1. It does not matter that the equations do not hold yet, since each step repairs them. As the target, take a tenth of the mean of $s_i \mu_i$.

</details>

## Theory

### Why not aim at 0 at once?

With the target 0, Newton's method runs straight toward the nearest wall and gets stuck there. A slack that is nearly 0 makes every further step tiny. With a positive target $t$, all products $s_i \mu_i$ are asked to be equal, and so every slack keeps away from 0. The solutions for all $t > 0$ form a curve through the middle of the region, the *central path*, that ends at a best plan. If the first two equations hold, then

$$b^\top \mu - c^\top x = (Ax + s)^\top \mu - (A^\top \mu)^\top x = s^\top \mu = m\, t$$

So on this curve, one knows at each moment how far away the best plan is, without knowing it. If each step lowers $t$ to a tenth, a dozen steps are enough for twelve digits.

### The step

From $A\,dx + ds = r_1$ with $r_1 = b - Ax - s$ follows $ds = r_1 - A\,dx$. From the third equation follows $d\mu_i = (t - s_i \mu_i - \mu_i\, ds_i) / s_i$. Put into $A^\top d\mu = r_2$ with $r_2 = c - A^\top \mu$, this gives

$$A^\top D A\, dx = r_2 - A^\top \left(\frac{t - s \mu - \mu\, r_1}{s}\right), \qquad D_{ii} = \mu_i / s_i$$

## Explanation

The price of a constraint is worth as much as the plan. It says what one more kilogram of flour would bring, as long as the same constraints are tight. A price of 0 belongs to something that is left over anyway. That each product $s_i \mu_i$ is 0 says exactly this: whatever is left over is worth nothing, and whatever is worth something is used up.

The older method, the *simplex*, walks from corner to corner. It is still in use, since it can start from the last solution when the problem changes a little. In the worst case it visits all corners, $2^n$ of them in a cube with $n$ dimensions that is bent in the right way. For the method through the middle, there is a proof that the number of steps grows only like $\sqrt{m}$, and in practice it hardly grows at all.

What grows is the work for one step: the matrix $A^\top D A$ has to be built and solved each time. In real problems nearly all entries of $A$ are 0, and the programs spend their skill on keeping it that way.

If a whole edge of the region is best, the simplex method ends at one of its corners, and this one in the middle of the edge. The second is often the more useful answer, but if you wanted a corner, you need another step at the end.

With small changes, the same method solves problems with curved constraints. That is what most programs for convex optimization do.

## Afterwards

<details>
<summary>How can one prove that a plan of a linear program is the best one?</summary>

With a price for each constraint, not negative, such that the prices times the rows give the objective. Then the prices times the right sides are a bound for every plan. If the plan reaches the bound, nothing can be better.

</details>

<details>
<summary>What does the price of a constraint tell you?</summary>

By how much the best value grows if there is one unit more of it. If something of it is left over, the price is 0.

</details>

<details>
<summary>What is the central path?</summary>

The curve of points where each slack times its price has the same positive value. As this value goes to 0, the curve leads through the inside of the region to a best plan.

</details>
