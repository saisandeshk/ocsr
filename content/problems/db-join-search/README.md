---
name: db-join-search
title: The best of 17 billion join orders (dynamic programming over sets)
tags: [databases, query optimizer, dynamic programming]
difficulty: Mastery
---

## Statement

A query with ten tables can be computed in 17,643,225,600 ways, and all of them give the same rows. The best one may take a second and the worst one a week. The database has a few milliseconds to choose. It can do that because a good plan for ten tables contains good plans for fewer tables, and there are only 1,023 groups of tables.

`tables` is a dictionary from the name of a table to the number of its rows, after the filters of the query. `joins` is a dictionary from pairs of names to the *selectivity* of the condition between these two tables: the share of all pairs of rows that fit together. The estimated number of rows of a group $g$ of tables, once joined, does not depend on the order:

$$\text{rows}(g) = \prod_{t \in g} \text{rows}(t) \cdot \prod_{\substack{(a, b) \in \text{joins} \\ a, b \in g}} \text{selectivity}(a, b)$$

A *plan* is the name of a table, or a pair `(left, right)` of plans that are joined. Its cost is the number of rows of all results that have to be built: the sum of $\text{rows}(g)$ over all joins in the plan, the last one included. A table alone costs nothing.

Write three functions.

- `rows(tables, joins, group)` returns the estimated number of rows, a `float`, for a set `group` of names.
- `price(tables, joins, plan)` returns the cost of a plan, a `float`.
- `best_plan(tables, joins, left_deep=False)` returns `(cost, plan)` for a cheapest plan of all tables. With `left_deep=True` it looks only at plans in which the right side of every join is a single table.

### Example

Five tables of a health service, and a question about the patients of one town and the drugs of one maker. Then the reason why databases still choose badly: a condition on the city and one on the postal code are treated as independent, and the 40,000 patients that are really there are estimated as 200. The search is perfect, and the plan is 12 times as expensive as it could be.

```python
tables = {
    "patients": 200, "visits": 5_000_000, "scripts": 20_000_000,
    "drugs": 100_000, "makers": 1,
}
joins = {
    ("patients", "visits"): 1 / 1_000_000, ("visits", "scripts"): 1 / 5_000_000,
    ("scripts", "drugs"): 1 / 100_000, ("drugs", "makers"): 1 / 500,
}
cost, plan = best_plan(tables, joins)
print(round(cost), plan)
print(round(best_plan(tables, joins, left_deep=True)[0]))

truth = tables | {"patients": 40_000}
print(round(price(truth, joins, plan)))
cost, plan = best_plan(truth, joins)
print(round(cost), plan)
```

```text output
5208 ((('patients', 'visits'), 'scripts'), ('drugs', 'makers'))
9008
1001800
81800 ('patients', ('visits', ('scripts', ('drugs', 'makers'))))
```

### Rules

- Each pair of tables occurs once in `joins`, in any order of the two names. The conditions connect all tables, directly or through others.
- A plan of `best_plan` never joins two sides without a condition between them. Such a join is called a *cross product*, and it would pair every row with every other. `price` accepts any plan, though.
- If several plans are cheapest, any of them is right. Which side of a join is left and which is right does not change the cost, but with `left_deep=True` the right side has to be a name.
- With one table, the result is `(0.0, name)`.
- 13 tables must not take more than a few seconds, whatever the conditions between them look like.
- The arguments are not changed.

### Hints

<details>
<summary>Hint 1: what does the last join of a best plan look like?</summary>

It joins two groups. Whatever these are, the rows of the result are the same, and what each side costs does not depend on the other side. So which plan has to be used for each side?

</details>

<details>
<summary>Hint 2: which groups come first?</summary>

Number the tables, and write a group as an integer with one bit for each table. If you go through the integers in ascending order, all parts of a group come before the group itself. All parts of `g` can be found with `part = (part - 1) & g`.

</details>

<details>
<summary>Hint 3: groups without a plan</summary>

If you never allow a cross product, some groups have no plan at all, like patients and drugs. They are not in your table of best plans. What does it mean if both parts have a plan, and there is a condition between them?

</details>

## Theory

### Why the best plan consists of best plans

Say that the cheapest plan for the group $g$ joins the parts $a$ and $b$. Its cost is $\text{cost}(a) + \text{cost}(b) + \text{rows}(g)$. If there were a cheaper plan for $a$, one could put it in, and the total would go down, because $\text{rows}(g)$ and the cost of $b$ stay as they are. That contradicts the assumption. So it is enough to remember one plan for each group.

### How much work it is

Each table is in the left part, in the right part, or not in the group. So there are $3^n$ ways to choose a group and to split it: 59,049 for ten tables, instead of 17 billion plans. With 20 tables it would be 3.5 billion, and then even this is too much.

## Explanation

The same idea has been in databases since System R in 1979. That one looked at left-deep plans only. They are fewer, about $n\,2^{n-1}$ steps, and every join has a stored table on one side, which may have an index. The example shows what this can cost: two small groups on both ends of a chain are best joined on their own first.

Real databases add the cost of reading, choose between several ways to join, and remember more than one plan for each group. For instance, a plan whose result is already sorted may be worth its price for a later step. PostgreSQL goes through the sets like you do. From 12 tables on it uses a random search, and the setting is called `geqo_threshold`.

The formula with the product of all selectivities assumes that the conditions have nothing to do with each other. Real data are not like that. An error of a factor of 10 at one table is carried on into every group that contains it, and with each further join another one can be multiplied to it. Studies with real data have found that wrong estimates of rows do far more harm than a simple formula for the costs. Newer systems therefore look at the true numbers while the query runs, and change the plan on the way.

## Afterwards

<details>
<summary>Why does the search for a join order only need one plan per group of tables?</summary>

The number of rows of a group is the same for each order. So what comes later depends only on which tables are joined, and the cheapest way to get there is always the right one.

</details>

<details>
<summary>What is a bushy plan, and when does it help?</summary>

A plan with a join whose two sides are both results of joins. It helps if there are selective conditions at different ends of the query, so that two small results can be built on their own.

</details>

<details>
<summary>What is the most frequent reason for a bad plan?</summary>

A wrong estimate of how many rows there are. Conditions are treated as independent, and in real data they often are not.

</details>
