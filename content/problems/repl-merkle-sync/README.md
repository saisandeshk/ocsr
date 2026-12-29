---
name: repl-merkle-sync
title: A million entries, and three of them differ (Merkle tree)
tags: [distributed-systems, replication, hashing, trees]
difficulty: Intermediate
---

## Statement

Two copies of a database should have the same content. One of them was away for an hour, and a few messages got lost. Which entries are different now? To send a million entries across the ocean in order to find three is out of the question. To send a hash of *everything* takes a moment, and says only that something is different.

Between these two lies a tree of hashes. The entries are spread over $2^d$ buckets by a hash of their key. Each bucket has a hash of its content. Two neighbors together have a hash of their two hashes, and so on up to the root. If two roots are equal, everything below is equal. If not, one looks at the two children, and goes on only where something differs.

The nodes have numbers. The root is 1, and the children of the node $i$ are $2i$ and $2i + 1$. So the buckets are the nodes from $2^d$ to $2^{d+1} - 1$, and the bucket $b$ is the node $2^d + b$.

`digest(*parts)` is given and returns a hash as a large number, and `bucket(key, depth)` says into which bucket a key belongs.

Write the class `Tree(depth)` and a function.

- `put(key, value)` stores an entry or replaces it. `remove(key)` takes it out, a `KeyError` if it is not there.
- `hash(node)` returns the hash of a node. For a bucket, it is all `digest(key, value)` of its entries combined with XOR (`^`), and 0 if it is empty. For all others, it is `digest(left, right)` with the hashes of the two children.
- `differences(tree, ask)` compares the tree with one on another machine and returns the sorted list of the buckets that differ. `ask(nodes)` gets a list of nodes and returns the list of their hashes over there. Each call is a trip across the ocean, so there are at most $d + 1$ of them.

### Example

```python
here, there = Tree(10), Tree(10)
for i in range(50_000):
    here.put(f"user {i}", i)
    there.put(f"user {i}", i)
there.put("user 7", "new")
there.remove("user 4711")
here.put("user 50000", 1)

asked = []

def ask(nodes):
    asked.append(len(nodes))
    return [there.hash(node) for node in nodes]

print(differences(here, ask), asked)
print([bucket(key, 10) for key in ("user 7", "user 4711", "user 50000")])
```

```text output
[486, 677, 764] [1, 2, 4, 4, 4, 6, 6, 6, 6, 6, 6]
[677, 764, 486]
```

Eleven trips and 51 hashes, and only three buckets of 1,024 are left, with about 50 entries each.

### Rules

- Both trees have the same depth, at least 0. With a depth of 0, the root is the only bucket.
- The order in which entries were put in must not have any influence on the hashes.
- `differences` never asks for a node whose parent is equal on both sides.
- `put` and `remove` are quick, also if hashes were asked for before. The tests do 20,000 changes, each followed by a look at the root.
- Keys are texts. Values are anything that has a unique `repr`.

### Hints

<details>
<summary>Hint 1: level by level</summary>

At each level, you have a list of nodes that may differ. Ask for all of them in one call, keep those that are different, and make their children the list for the next level.

</details>

<details>
<summary>Hint 2: XOR takes itself back</summary>

`h ^ x ^ x` is `h`. So an entry can be taken out of the hash of its bucket without looking at the others.

</details>

<details>
<summary>Hint 3: which hashes change with one entry?</summary>

Only those on the way from the bucket to the root. The parent of a node is `node // 2`. You can compute them anew at once, or throw them away and compute them when somebody asks.

</details>

## Theory

### How many hashes are compared?

If $k$ buckets differ, then at each level at most $k$ nodes differ, and each has two children that are asked for at the next level. So one asks for at most

$$
1 + 2 k d
$$

hashes. For three differences and $d = 10$ this is 61, for a million buckets ($d = 20$) it is 121. The number of entries does not appear in it at all.

The buckets are the other half of the cost. In the end, the entries of the buckets that differ have to be exchanged, $n / 2^d$ for each. If one difference lies in each bucket, the tree has saved nothing. That is why such trees are used where one expects *few* differences.

## Explanation

Equal hashes are taken for equal contents. This is not certain, only very likely. With 64 bits, two different buckets have the same hash once in $1.8 \cdot 10^{19}$ cases. For repairing copies, this is good enough. It is a different matter if somebody *wants* to deceive you. Then the hash has to be a cryptographic one with 256 bits, and the XOR of entries is not allowed either, since one can construct entries that cancel each other.

The other weak point is the edge of the buckets. Both sides have to cut the keys in the same way. If the ranges are moved because a machine was added, all trees have to be computed anew. In Cassandra, the trees are built anew for each repair, which reads all data once. So one chooses a quiet hour for it.

The same idea is found in many places. In Git, a folder is the hash of its entries, and so two versions of a project are compared without looking into folders that have not changed. In Bitcoin, a phone can check that a payment is in a block with about a dozen hashes in place of the whole block. Certificate Transparency makes the logs of the authorities that sign web pages checkable in this way.

Copies need this as the last of three nets. [Notes and repairs while reading](repl-quorum) take care of what is noticed at once. The tree finds what nobody has noticed.

## Afterwards

<details>
<summary>How do two copies find a few differences without sending all entries?</summary>

They compare the hashes of the roots of two trees. Where two hashes differ, they compare those of the children. After as many steps as the tree has levels, only the buckets with differences are left.

</details>

<details>
<summary>How many hashes are compared if k of the buckets differ and the tree has d levels below the root?</summary>

At most $1 + 2kd$, whatever the number of entries.

</details>

<details>
<summary>When does a Merkle tree not help in comparing copies?</summary>

If there are so many differences that nearly every bucket has one, or if the two sides cut the keys in different ways.

</details>
