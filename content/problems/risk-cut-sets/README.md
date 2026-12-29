---
name: risk-cut-sets
title: Which failures are enough to bring everything down? (minimal cut sets)
tags: [architecture, reliability, risk, trees]
difficulty: Intermediate
---

## Statement

There are two of everything: two servers, two databases, two power lines. The drawing looks reassuring. Then both servers go down within a second, because both ask the same small service for their settings, and nobody had thought of it.

One finds such places with a tree that describes how the whole thing can *fail*. It is called a fault tree. A leaf is the name of a part that can break. `AnyOf(branches)` fails if at least one of its branches fails, `AllOf(branches)` only if all of them do. The same part may appear in several places.

A *cut set* is a set of parts whose common failure brings everything down. It is *minimal* if this is no longer true as soon as one part is left out. The minimal cut sets are the complete list of the weak points. A set with a single part in it is what you were looking for.

Write three functions.

- `cut_sets(tree)` returns the set of all minimal cut sets, each one a `frozenset` of names.
- `chance(sets, p)` returns the sum of the probabilities of the cut sets. `p` is a dictionary with the probability that a part is broken, and the parts fail independently. For rare failures, this is nearly the probability that everything is down.
- `share(sets, p)` returns a dictionary from each part that appears in a cut set to the share of `chance` that would vanish if this part never broke.

### Example

```python
def server(name):
    return AnyOf([name, "power " + name, "settings"])

database = AllOf(["db 1", "db 2"])
tree = AnyOf([AllOf([server("a"), server("b")]), database])
sets = cut_sets(tree)
for each in sorted(sets, key=lambda s: (len(s), sorted(s))):
    print(sorted(each))

p = dict.fromkeys(["a", "b", "db 1", "db 2", "power a", "power b"], 0.01)
p["settings"] = 0.001
print(round(chance(sets, p), 6), round(share(sets, p)["settings"], 2))
```

```text output
['settings']
['a', 'b']
['a', 'power b']
['b', 'power a']
['db 1', 'db 2']
['power a', 'power b']
0.0015 0.67
```

The service for the settings is ten times as reliable as all other parts, and is still responsible for two thirds of all failures.

### Rules

- A tree is a name (a text), an `AnyOf` or an `AllOf`. The branches are trees, and there is at least one.
- If one cut set contains another one, it is not minimal and is not in the result.
- `chance` may be greater than 1 if the probabilities are large. This is accepted.
- There may be a few dozen parts. To try out all $2^n$ combinations is not possible then.

### Hints

<details>
<summary>Hint 1: from the leaves to the root</summary>

Assume you know the cut sets of all branches. For `AnyOf`, each of them is enough on its own. For `AllOf`, one needs one from *each* branch, together.

</details>

<details>
<summary>Hint 2: throwing away in time</summary>

If two branches have a part in common, the union of two sets can be smaller than expected, and make others superfluous. Remove these at each node and not only at the end. Otherwise there are too many.

</details>

## Theory

### Why the sum is nearly right, and never too small

Everything is down exactly if at least one minimal cut set has failed completely. For the probability of "at least one of several events", the sum of the single probabilities is an upper bound:

$$
P(A_1 \cup A_2 \cup \dots) \le P(A_1) + P(A_2) + \dots
$$

The two sides differ by the cases in which two of these events occur together, since these are counted twice. If each part is broken with a probability around 0.01, a set of two parts has a probability around $10^{-4}$, and two such sets at once around $10^{-6}$ or less. So the error is in the range of one percent of the result, and to the safe side.

## Explanation

The numbers are the less important half. Whether a part is broken for 0.1 or 0.2 percent of the time, nobody knows exactly. But that a *single* part is enough is a statement without any numbers, and it is the one that people remember. So first look at the sets with one element, then at those with two.

The result is only as good as the tree. The parts that people forget are always the same ones: the name service, the certificate that expires on the same day everywhere, the account with the cloud provider, the new version that is installed on all machines at the same time, the one person who knows the password. For finding them, there are workshops in which everybody first writes down on their own what could break. If the loudest person begins, the others see only what this person sees.

The second assumption is independence. Two disks from the same box, installed on the same day, do not fail independently of each other. If the servers are overloaded, one failure even *causes* the next one, because the rest has to take over its work. Such a common cause belongs into the tree as a part of its own.

The method comes from the technology of rockets and nuclear power plants, where the trees have thousands of leaves. If you need the exact probability and there are few parts, you can [go through all combinations](rel-availability).

What should one repair first? `share` answers this. In the example, a third and a fourth server would change nothing worth mentioning. To store the settings on the servers as a copy that is used when the service does not answer removes two thirds of all failures.

## Afterwards

<details>
<summary>What is a minimal cut set?</summary>

A set of parts whose common failure is enough to bring down the system, and from which no part can be left out.

</details>

<details>
<summary>What does a cut set with a single element mean?</summary>

A part that brings down everything on its own, however many copies there are of all others.

</details>

<details>
<summary>Why may one add up the probabilities of the cut sets, though several can occur together?</summary>

The sum is never too small. And if failures are rare, two sets at the same time are so unlikely that the error does not matter.

</details>
