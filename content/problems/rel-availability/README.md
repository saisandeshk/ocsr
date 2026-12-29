---
name: rel-availability
title: Everything is there twice, except for one thing (availability)
tags: [system-design, reliability, probability]
difficulty: Intermediate
---

## Statement

A shop runs in two data centers, each with its own servers and its own database. If one of them burns down, the other takes over. Then the shop is offline for an hour, in both places, because of an entry in the one system that both of them use. How often will this happen? And which part should one make better first?

There are two well-known rules. If all of several parts are needed, their availabilities are multiplied. If one of them is enough, the probabilities of a failure are multiplied. Both hold only for parts that have nothing in common. As soon as one part is used in two places, they give a wrong number. What always works is slower: go through all possible states of the system.

`parts` is a dictionary from the name of a part to its *availability*, the probability that it works at a given moment. The parts fail independently of each other. `works` is a function that gets the set of the parts that are working, and says whether the whole system works.

Write two functions.

- `availability(parts, works)` returns the probability that the system works.
- `importance(parts, works)` returns a dictionary from the name of a part to the availability that the whole system would *gain* if this part never failed.

### Example

Two data centers with a server and a database each. Both need the same name service, which is the most reliable part of all.

```python
def shop(up):
    return "names" in up and ({"app1", "db1"} <= up or {"app2", "db2"} <= up)

parts = {"names": 0.9995, "app1": 0.99, "db1": 0.995, "app2": 0.99, "db2": 0.995}
year = 365 * 24
print(f"{(1 - availability(parts, shop)) * year:.1f} hours a year")
for name, gain in importance(parts, shop).items():
    print(f"{name:6} {gain * year:.2f} hours")
```

```text output
6.3 hours a year
names  4.38 hours
app1   1.30 hours
db1    0.65 hours
app2   1.30 hours
db2    0.65 hours
```

The part that fails twenty times less often than a server is the one that is worth the effort.

### Rules

- There are at most 14 parts, so that all states can be gone through.
- `works` gets a `set` or `frozenset` of names. It may be any function, also one for which more parts make things worse.
- If a part is 1 or 0 already, everything goes on as usual.
- The order in the result of `importance` is that of `parts`. `parts` is not changed.

### Hints

<details>
<summary>Hint 1: the probability of one state</summary>

A state is a yes or no for each part. The parts are independent. So one multiplies: the availability for each part that works, and 1 minus the availability for each one that does not.

</details>

<details>
<summary>Hint 2: a part that never fails</summary>

You have a function that works for any probabilities. Call it with a changed copy.

</details>

## Theory

### One part at a time

Let $A$ be the availability of the system, $p$ that of one part, $A_1$ that of the system if this part surely works, and $A_0$ if it surely does not. Then

$$
A = p \, A_1 + (1 - p) \, A_0
$$

So $A$ is a straight line in $p$. If the part never failed, one would gain

$$
A_1 - A = (1 - p)(A_1 - A_0)
$$

This is a product of two things: how often the part fails, and how much it matters when it does. A part that is there twice has a small second factor. A part that all others need has a second factor of nearly 1.

### What two copies can bring

If a system consists of two equal halves, each with the availability $a$, and nothing in common, it fails with the probability $(1 - a)^2$. With $a = 0.985$ this is 0.0002, two hours a year in place of 131. With a common part of 0.9995, more than four hours are added at once, and no third data center will ever take them away.

## Explanation

The assumption that hurts most stands in a single word: *independently*. Two servers get the same faulty update in the same minute. Two databases fill up on the same day, because they have the same data. When one data center fails, the other has twice the load and falls over. The computed number is therefore the best case. One can put common causes into the model as parts of their own: "the update is good", with 0.999. Then one sees what they do.

People who multiply the nines of all parts are often surprised in the other direction too. Ten services that are each there 99.9 percent of the time, and all of them needed, give 99.0 percent. It gets better if a service is not needed any more: the page is shown without the recommendations when their service is silent. In the model, one removes a name from the condition, and this costs less than another data center.

A large system has more than 14 parts. Then one cuts it into pieces that have nothing in common and calculates each piece on its own. Or one looks only at [the smallest groups of parts that bring everything down](risk-cut-sets). Their probabilities, added up, are nearly the right number as long as failures are rare.

## Afterwards

<details>
<summary>How available is a system that needs ten parts with 99.9 percent each?</summary>

$0.999^{10}$, about 99.0 percent. Everything that is needed multiplies.

</details>

<details>
<summary>Why are the rules for "all needed" and "one is enough" not sufficient for real systems?</summary>

They hold for parts that have nothing in common. If one part is used by both copies, the copies no longer fail independently.

</details>

<details>
<summary>What decides which part should be improved first?</summary>

How often it fails, times how much its failure matters for the whole. A very reliable part that everything needs can come before a poor one that is there twice.

</details>
