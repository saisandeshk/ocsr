---
name: production-inference-simulate-speculative-decoding
title: Several guesses at once (a tree of drafts)
tags: [decoding, trees]
difficulty: Advanced
---

## Statement

[Speculative decoding](research-spec-acceptance) lets a small model write ahead, and the large one checks the whole draft in a single pass. If the third word of the draft is wrong, the rest is wasted. But often the small model had the right word as its *second* choice. So one can draft a tree: after "the" come "cat" and "dog", after "cat" come "sat" and "is". The large model checks all of its nodes in one pass, and one follows the branch that it agrees with. Medusa and EAGLE work like this.

The tree is a list of nodes, each a pair `(parent, token)`. `parent` is the number of another node, or $-1$ for a node right after the text. A parent always comes before its children. For the check, the large model needs to know which nodes each one may see, and says for each node which token it would write after it.

Write

- `visible(tree)`: a boolean array $(K, K)$ for $K$ nodes. Entry $(i, j)$ says whether $j$ is on the way from the text to node $i$, node $i$ included. This is the attention mask among the nodes.
- `accept(tree, first, after)`: `first` is the token that the large model writes right after the text, and `after[i]` the one that it writes after node $i$. Follow the tree: go to the child that holds the wanted token, take the next wanted token from there, and so on. When there is no such child, stop. Return the list of all tokens that are added to the text: those of the nodes on this way, and at the end the wanted token for which there was no child.

### Example

```python
#              0            1            2            3            4
tree = [(-1, "cat"), (-1, "dog"), (0, "sat"), (0, "is"), (3, "black")]
print(visible(tree).astype(int))
print(accept(tree, "cat", ["is", "ran", "on", "asleep", "."]))
print(accept(tree, "bird", ["is", "ran", "on", "asleep", "."]))
```

```text output
[[1 0 0 0 0]
 [0 1 0 0 0]
 [1 0 1 0 0]
 [1 0 0 1 0]
 [1 0 0 1 1]]
['cat', 'is', 'asleep']
['bird']
```

In the first case, one pass has given three tokens. A draft in a single line, "cat sat …", would have given two.

### Rules

- Two children of the same node never hold the same token. The same token may stand in different places of the tree.
- The tree can be empty. Then the mask has the shape $(0, 0)$, and the only token is `first`.
- The result always has at least one token.

### Hints

<details>
<summary>Hint 1: a row from another row</summary>

What can a node see? Everything that its parent can see, and itself. Since parents come first, the row of the parent is ready already.

</details>

<details>
<summary>Hint 2: finding a child</summary>

A dictionary from `(parent, token)` to the number of the node answers the question "is there a child of this node with this token?" at once.

</details>

## Theory

### Why the large model can check a tree in one pass

In a usual pass, each word sees all words before it. Here, the nodes stand one after the other in a row, but "dog" must not see "cat", because they are two *alternatives* for the same place. The mask takes care of that: each node sees the text and its own ancestors, and nothing else. So for each node, the model computes what it would have computed if only this branch existed. The position of a node, for the position vectors, is its depth in the tree and not its place in the row.

### What a tree is worth

Say that the small model's first choice is right with a probability of 60 %, and one of its first three with 85 %. A single line of three words gives $1 + 0.6 + 0.36 + 0.22 = 2.2$ tokens per pass on average. A full tree with three choices and three levels gives $1 + 0.85 + 0.72 + 0.61 = 3.2$, with 39 nodes instead of 3. In practice, one does not take a full tree: the places that are rarely reached are cut off.

## Explanation

`visible` copies the parent's row and adds the node itself. The rows of a tree of 60 nodes are a small table that can be computed once, as long as the shape of the tree is fixed.

The tokens that come out are exactly those that the large model would have written alone, one pass after the other. The tree changes the speed and never the text. This holds for greedy decoding, as here. With sampling, one accepts a node with a certain [probability](research-spec-acceptance).

After the step, the cache of the large model holds the vectors of all nodes. Only those on the accepted way are kept, and they have to be moved together.

## Afterwards

<details>
<summary>What does a tree of drafts bring over a single line?</summary>

If the small model's first choice is wrong but its second is right, the draft goes on. More tokens are accepted per pass of the large model.

</details>

<details>
<summary>What may a node of the tree see when the large model checks all nodes in one pass?</summary>

The text and its own ancestors. Nodes of other branches are alternatives for the same places and have to be hidden by the mask.

</details>
