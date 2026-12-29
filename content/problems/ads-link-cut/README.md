---
name: ads-link-cut
title: The cheapest network, after every single offer (link-cut trees)
tags: [trees, graphs, amortized analysis]
difficulty: Mastery
---

## Statement

A company rents cables between towns, and wants the cheapest network that connects them. Every day there is a new offer. If it closes a ring, the most expensive cable of this ring can go. So each day one question has to be answered: which is the worst cable on the way from this town to that one? To walk along the way costs as many steps as it is long. A *link-cut tree* answers in about $\log n$ steps, also when the network is one line of a million cables, and it can be changed as quickly.

The network is a forest of `Node`s with a `weight`. It is cut into *lines*. Every node belongs to exactly one line, which runs down the tree from a node to one of its children, to one of the children of this one, and so on. Each line is stored in a binary tree of its own, made of `left`, `right` and `parent`. Read from left to right, it gives the line from top to bottom. The top of a binary tree has as `parent` the node of the forest that its line hangs from, or `None`. That node does not have it as a child, and by this `is_top(x)` recognizes a top.

Write

- `splay(x)`, which brings `x` to the top of its binary tree by rotations.
- `path(a, b)`, which rebuilds the lines so that one of them has exactly the nodes on the way from `a` to `b`, with `a` first. It returns the top of its binary tree, or `None` if no way leads from `a` to `b`.
- `link(a, b)` and `cut(a, b)`, which join two trees by making `a` and `b` neighbors, and separate two neighbors.
- `cheapest(n, offers)`. There are `n` towns and no cable at the beginning. The offers `(town, town, price)` arrive one after the other. The result is a list with the price of the cheapest network after each of them.

In `x.heaviest`, each node knows the node with the largest weight in the binary tree below it, itself included. `pull(x)` computes it from the children. The mark `x.flipped` says that everything below `x` still has to be read the other way around, and `push(x)` does this for one node and passes the mark on.

### Example

A network of four towns. The offers for 5 and for 2 push out an older cable, and the one for 6 is refused. Then all possible cables between 25, 50 and 100 towns, each with a random price between 0 and 1.

```python
import random

offers = [(0, 1, 4), (1, 2, 7), (2, 0, 5), (0, 2, 6), (3, 1, 8), (0, 3, 2)]
print(cheapest(4, offers))
rng = random.Random(1)
for n in (25, 50, 100):
    offers = [(a, b, rng.random()) for a in range(n) for b in range(a)]
    print(n, len(offers), round(cheapest(n, offers)[-1], 2))
```

```text output
[4, 11, 9, 9, 17, 11]
25 300 0.81
50 1225 1.29
100 4950 1.1
```

There are more and more towns to connect, and the price does not grow with them. For large $n$ it comes closer and closer to $\zeta(3) = 1 + \frac18 + \frac1{27} + \frac1{64} + \dots \approx 1.202$.

### Rules

- `splay` keeps the order of the binary tree, all `heaviest`, and the parent of the old top, which becomes that of `x`. The nodes above `x` may be flipped, and so may `x`. `rotate` must not meet a flipped node.
- `splay` makes deep trees shallow: if the lowest node of a chain of 1,000 nodes is splayed, the height afterwards is at most 502.
- `path(a, a)` is a line with one node. `path(a, b)` may change which node is the root of a tree of the forest.
- `link` is called only for nodes in different trees, and `cut` only for neighbors, in any order of the two.
- For `cheapest`, a cable is a node too, between its two towns, and the towns have the weight $-\infty$. As long as not all towns are connected, the price is that of the cheapest cables that connect what can be connected. If prices are equal, the sum is the same whichever cable stays.
- With 10,000 nodes in one line, some hundred calls of `path`, `cut` and `link` take well under a second.

### Hints

<details>
<summary>Hint 1: two rotations at a time</summary>

If you always rotate `x` over its parent, a chain stays a chain. Look at the grandparent as well. If `x` and its parent are children on the same side, which of the two has to be rotated first, so that the chain folds? And before anything is rotated, the marks on the way from the top to `x` have to be pushed, from above.

</details>

<details>
<summary>Hint 2: a line from the root to x</summary>

Splay `x`. To its right are now the nodes below it on its line. Cut them off: they keep `x` as parent, and `x` forgets them. Then go to the parent of `x`, which lies on another line. Splay it, and replace what it has on its right by the line that you come from. Go on until there is no parent.

</details>

<details>
<summary>Hint 3: from any node to any other</summary>

A line can only run from the root downward. So make `a` the root first. What happens to the tree of the forest if the line from the root to `a` is read the other way around? One mark is enough for that.

</details>

## Theory

### Why so few lines have to change

`path` changes from one line to the next, and each change costs one splay. How often does this happen? Call the step from a node to its child *heavy* if the child has more than half of all the nodes below its parent, and *light* otherwise. With each light step the number of nodes below is at least halved, so on the way from the root to any node there are at most $\log_2 n$ light steps.

Each change puts a step into a line that was not in one. If the step is light, there are at most $\log_2 n$ of them per call. If it is heavy, it must have been thrown out of a line before, or it was never in one. It was thrown out by a light step at the same node, since a node has at most one heavy child, or because a line was made to end there, which happens once per call. So over many calls there are at most as many heavy changes as light ones, plus one per call, plus $n$. That makes about $2 \log_2 n$ changes per call on average, as long as the tree itself stays the same.

This alone gives $\log^2 n$ steps, because a splay costs $\log n$. A finer count shows that the splays of one call together cost only $O(\log n)$ on average: they climb through trees of growing size, and each one pays only for how much it climbs.

## Explanation

`path(a, b)` consists of two calls of the same function, one mark in between, and all other operations follow from it. For `cut(a, b)`, the line has two nodes, so `a` is the left child of `b`, and the link between them can be removed. For `link(a, b)`, make `a` the root of its tree, and let it hang from `b`.

The cable is a node between two towns, because a binary tree has nothing to store on its edges. Otherwise each node would have to know the cable to its parent, and when the root changes, all the parents on the way change too.

Pushing the marks is where most first versions fail. Whoever rotates before the nodes above are pushed mixes left and right, and the way comes out in a wrong order, but only after some changes of the root. So the tests compare thousands of random steps with a plain search.

Rotating `x` again and again also brings it to the top, and all answers are right. It only does not make the tree shallower, and a line of 10,000 nodes then takes 10,000 steps each time. The order of two rotations decides whether the promise of $\log n$ holds.

If only cables are added and never removed, and you want to know only whether two towns are connected, groups that merge (union-find) are much simpler. If all offers are known in advance, sort them. The link-cut tree is for the case in which things come and go. Sleator and Tarjan invented it to find the largest flow through a network, where the narrowest pipe on a way is asked for again and again.

A single answer can be slow. Only the sum over many is guaranteed. And since each question changes the tree, two threads cannot ask at the same time without a lock.

## Afterwards

<details>
<summary>A new cable closes a ring in the cheapest network. What has to be done?</summary>

Find the most expensive cable of the ring, which is the new one or the worst on the way between its two ends. Remove that one. The rest is the cheapest network again.

</details>

<details>
<summary>What does a link-cut tree do that groups that merge (union-find) cannot do?</summary>

It can take connections away again, and it answers questions about the way between two nodes, such as the largest weight on it.

</details>

<details>
<summary>Why does a splay look at the grandparent and not only at the parent?</summary>

If a node is rotated over its parent again and again, a chain stays as deep as it was. If the parent is rotated first when both are on the same side, all nodes on the way get about half as deep. The bound for the average cost depends on this.

</details>
