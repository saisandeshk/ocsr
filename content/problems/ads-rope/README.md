---
name: ads-rope
title: Edit a text with a billion billion letters (ropes)
tags: [trees, persistence, strings]
difficulty: Mastery
---

## Statement

To insert a word in the middle of a string, everything behind it has to be copied. For a text of a few pages nobody notices. In a *rope* the text hangs in the leaves of a balanced tree, and to insert, delete or join means to build a few new nodes at the top. Parts can be shared, so a text can also contain itself. This is how you get a text of $10^{18}$ letters into the memory of a laptop, and edit it.

A rope is `None` for the empty text, or a `Rope(length, height, left, right, text)`. A leaf has a `text` of at least one letter and the height 0. An inner node has two ropes as children, and its height is one more than the larger of theirs. The functions `leaf(text)` and `node(left, right)` make them, and a rope is never changed afterwards. In a *balanced* rope the heights of the two children differ by at most 1, at every node. All ropes that your functions get and return are balanced.

Write four functions.

- `read(rope, start, stop)` returns the letters from `start` to before `stop` as a string.
- `join(a, b)` returns the rope for the text of `a` followed by that of `b`.
- `split(rope, i)` returns two ropes: the first `i` letters, and the rest.
- `repeat(rope, times)` returns the text `times` times in a row.

### Example

A text of $3 \cdot 10^{18}$ letters. A word is inserted in the middle, and the old text is still there.

```python
text = repeat(leaf("na "), 10**18)
print(text.length, text.height)

left, right = split(text, 1_500_000_000_000_000_000)
changed = join(join(left, leaf("batman ")), right)
print(changed.length - text.length, changed.height)
print(read(changed, 1_499_999_999_999_999_994, 1_500_000_000_000_000_010))
print(read(text, 1_499_999_999_999_999_994, 1_500_000_000_000_000_010))
```

```text output
3000000000000000000 60
7 60
na na batman na 
na na na na na n
```

### Rules

- `read` gets `0 <= start <= stop <= length` and visits only the parts that lie in between: a few letters of a huge text come at once. For `None` it returns `""`.
- `join` works for `None` on both sides, and does not cut or merge leaves. It makes at most a constant number of new nodes for each step of difference between the two heights.
- `split` gets `0 <= i <= length`, and gives `None` for an empty side. If the cut goes through a leaf, this leaf becomes two. For a rope of height $h$ it may take some hundred steps for $h = 60$, and not $2^h$.
- `repeat` with `times = 0` returns `None`. The number of steps grows with the logarithm of `times`.
- Do not compare ropes with `==`. Python would walk through all $10^{18}$ letters.

### Hints

<details>
<summary>Hint 1: join two trees of different heights</summary>

If the heights differ by at most 1, one `node` is enough. If `a` is higher, `b` belongs somewhere on its right edge: join `a.right` with `b`, and put the result beside `a.left`. By how much can the result be higher than `a.right` was?

</details>

<details>
<summary>Hint 2: repair a difference of two</summary>

Let the right side be 2 higher than the left one. Take the right side apart. If its own right child is at least as high as its left child, put the left child to the left side. Otherwise the inner grandchild is the one that is too high: take this one apart too, and give one half to each side.

</details>

<details>
<summary>Hint 3: split and join work together</summary>

To cut at `i`, look at which child the cut goes through. Cut this child, and the other one stays whole. Then something has to be joined again. And `repeat` is the same trick as computing a power by squaring.

</details>

## Theory

### How high can the tree be?

Let $m_h$ be the smallest number of leaves in a balanced rope of height $h$. One child has the height $h - 1$, and the other one at least $h - 2$. So $m_h = m_{h-1} + m_{h-2}$ with $m_0 = 1$ and $m_1 = 2$, the Fibonacci numbers. They grow like $1.618^h$, so a rope with $n$ leaves has a height of at most about $1.44 \log_2 n$. For $10^{18}$ leaves that is 86.

### Why split is not slower than one walk

`split` goes down once, and on the way back it joins one piece for each level. A join costs as much as the difference of the two heights. The pieces get higher from joint to joint, and the sum of the differences telescopes: together they cost about as much as the height of the tree, not its square.

## Explanation

Nothing is changed in place, so every version of the text stays. An editor gets its undo for free: it keeps the old root. The two versions share all but a few dozen nodes.

A text can contain itself only for this reason. `repeat` makes 60 nodes, each of which has the same rope as both children. If somebody could change a letter in one of them, it would change in $2^{60}$ places.

The height has to be stored in each node. Computing it when it is needed would visit the whole tree.

The usual mistake in `join` is the second case of the repair. Moving the left child over is right only if it is not higher than the right one. If it is, the new left side would be 2 higher than the rest. A test with random joins finds that quickly.

Real editors use trees like this with larger leaves, some hundred letters each, since a leaf for every letter would waste memory. They also keep the number of line breaks in each node, so that "go to line 40,000" is one walk down. In many languages, joining strings in a loop is slow because each `+` copies everything. A rope makes each of them cheap, and pays with a walk through a tree when you read.

## Afterwards

<details>
<summary>What does a rope gain over a string, and what does it lose?</summary>

Joining, cutting and inserting take logarithmic time, and old versions stay. Reading a single letter takes a walk down the tree instead of one step.

</details>

<details>
<summary>How do you join two balanced trees of very different height?</summary>

Go down on the edge of the higher one until the heights fit, put the other one there, and repair the balance on the way back up.

</details>

<details>
<summary>How can a text of 10^18 letters fit into memory?</summary>

Nodes are shared. Each doubling needs one new node whose two children are the same rope, so about 60 nodes are enough.

</details>
