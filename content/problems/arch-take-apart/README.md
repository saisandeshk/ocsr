---
name: arch-take-apart
title: What can leave the large program first, and what only together? (strongly connected components)
tags: [architecture, graphs]
difficulty: Advanced
---

## Statement

A program has grown for ten years, and now some parts of it should run on their own. Which ones first? If a part leaves that uses three others, it has to call back into the old program over the network, and the old program calls it as well. Then one has two programs that cannot live without each other, and none of the advantages. It is better to begin with what uses nobody, then to take what uses only the parts that have already left, and so on.

But often there are parts that use each other in a circle. None of them can leave before the others. They have to go together, or one has to cut the circle first. And then it is good to know at which place a single cut is enough.

`uses` is a dictionary from each module to the set of the modules that it uses. Write two functions.

- `waves(uses)` returns a list of waves. Each wave is a list of groups, and each group is a sorted list of modules. Two modules are in the same group if each of them uses the other one, directly or through others. A group is in the first wave if it uses nobody outside of the group. Otherwise, it is in the wave right after the last one that contains something it uses. Within a wave, the groups are sorted.
- `cuts(uses, group)` gets such a group and returns the sorted list of all pairs `(a, b)` with the following property: `a` uses `b`, both are in the group, and if this single use did not exist, the group would fall apart into at least two.

### Example

```python
uses = {
    "clock": set(), "tax": {"clock"}, "mail": {"clock"},
    "prices": {"tax", "stock"}, "stock": {"clock", "orders"},
    "orders": {"prices", "mail", "stock"}, "report": {"orders", "tax"},
}
for i, wave in enumerate(waves(uses), 1):
    print(i, *wave)
print(cuts(uses, ["orders", "prices", "stock"]))
```

```text output
1 ['clock']
2 ['mail'] ['tax']
3 ['orders', 'prices', 'stock']
4 ['report']
[('orders', 'prices'), ('prices', 'stock'), ('stock', 'orders')]
```

Orders, prices and stock hold each other. If the stock did not use the orders, or the orders did not use the prices, the circle would be smaller or gone. That the orders use the stock is not worth a cut, since they also reach it through the prices.

### Rules

- Every module that is used is also a key of `uses`. A module may use itself. This has no meaning here.
- A module that is in no circle is a group of its own.
- There may be some thousand modules, also in a long chain. A recursion that goes down one step for each module reaches the limit of Python.
- For a group with one module, `cuts` returns an empty list.

### Hints

<details>
<summary>Hint 1: who belongs together?</summary>

From a module, you can reach everything that it uses, directly or through others. If you turn all arrows around, you reach everything that uses it. What is in both sets?

</details>

<details>
<summary>Hint 2: all groups in one go</summary>

To do this for each module takes too long. Two walks through the graph are enough. In the first one, note in which order the modules are *finished*, that is, when everything that can be reached from them has been visited. In the second one, follow the arrows in the opposite direction and begin with the module that was finished last. Everything that is still unvisited and can be reached is one group.

</details>

<details>
<summary>Hint 3: when has a group fallen apart?</summary>

As long as one module reaches all others and is reached by all others, the group holds together. So for each use in question, two walks are enough.

</details>

## Theory

### Why two walks find the groups

Consider the groups as points, and draw an arrow from one to another if something in it uses something in the other. There can be no circle in this picture, since the groups in it would be a single one.

Let the group $A$ use the group $B$. Then in the first walk, along the arrows, the last module of $A$ is finished after all of $B$. If the walk comes to $A$ first, it goes from there into $B$ and has to come back. If it comes to $B$ first, it finishes $B$ without ever getting to $A$, because there is no way.

So the module that is finished last of all belongs to a group that nobody else uses. In the second walk, along the arrows in the opposite direction, one cannot leave this group, since an arrow into it does not exist. One finds exactly the group. Then it is removed, and the same holds for the rest.

## Explanation

The waves are a plan, and also a finding. If 70 of 100 modules are in one group, then no order helps, and the first job is not to divide the program but to untangle it. The number of modules in the largest group is a good number to watch over months. In a program that nobody takes care of, it only grows.

The list of the cuts is not a list of orders. To remove a use, one can turn it around, so that [the other side supplies what is needed](pattern-injector). Or one makes a third module out of what both need. Or the stock does not call the orders anymore but [announces that something has changed](pattern-observer). Which of these is right has to do with the meaning and not with the graph.

If the list is empty although there is a circle, then the modules are tied to each other in several ways. Nobody untangles this with a single change, and it may well be that they are one thing in truth.

What the picture does not show are the tables. Two modules that never call each other but write into the same table cannot be separated either. So one should enter "reads or writes the table of" as a use as well. In practice, this is where most of the work is.

And the best first candidate is not always in the first wave. A clock that everybody needs would be the first by the rule, but it brings nothing to run it on its own. It becomes a library. One looks for something in the early waves that changes often, or that needs to grow on its own.

## Afterwards

<details>
<summary>Why should a part that uses nobody leave a large program first?</summary>

Afterward, the old program calls the new service, but not the other way around. Otherwise, both depend on each other, now over the network.

</details>

<details>
<summary>What is a strongly connected component?</summary>

A largest possible group of nodes in which each can be reached from each other one along the arrows.

</details>

<details>
<summary>What do you do with modules that use each other in a circle?</summary>

Take them out together, or cut the circle: turn a dependency around, take the common part out of both, or let one announce what the other wants to know.

</details>
