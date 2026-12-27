---
name: agentic-diverse-retrieval-mmr
title: "Search results that do not repeat each other"
tags: [agents, retrieval, embeddings]
difficulty: Intermediate
---

## Statement

A search for the five best passages often finds the same passage five times: the original, two copies, and two pages that quote it. For a prompt with little room this is a waste. Maximal marginal relevance, MMR, picks one document after the other, and each time it weighs two things: how well a document fits the question, and how similar it is to what has been picked already.

$$\text{next} = \arg\max_{i \notin S}\;\; \lambda \cos(q, d_i) - (1 - \lambda) \max_{j \in S} \cos(d_i, d_j)$$

$S$ is the set of the documents picked so far. For the first pick it is empty, and the second term is 0. With $\lambda = 1$ this is a plain search. The smaller $\lambda$ is, the more a repetition costs.

Write `mmr_select(query, docs, k, lam)`. `query` is a list of `d` numbers and `docs` a list of `n` such lists, the embeddings. It returns a list with the indices of `k` documents, in the order in which they were picked.

### Example

Documents 0 and 1 say nearly the same, document 2 fits a little less and says something new. A plain search returns the pair. With a small $\lambda$ even document 3 wins, which has nothing to do with the question: being different is not enough.

```python
query = [1.0, 0.0]
docs = [[0.95, 0.31], [0.96, 0.28], [0.8, -0.6], [-0.2, 1.0]]
for lam in (1.0, 0.7, 0.3):
    print(lam, mmr_select(query, docs, 2, lam))
```

```text output
1.0 [1, 0]
0.7 [1, 2]
0.3 [1, 3]
```

### Rules

- If several documents are equally good, the lowest index is picked.
- Fewer than `k` documents: all of them are returned, each one once. No documents: an empty list.
- The cosine with a vector of zeros is 0. Similarities can be negative.
- Do not compare a pair of documents twice. With 1000 documents and `k = 40`, that is the difference between 40,000 and 800,000 comparisons.

### Hints

<details>
<summary>Hint 1: make the cosine a product</summary>

If all vectors have length 1, the cosine is a dot product. How do you get the similarity of the question to all documents in one step?

</details>

<details>
<summary>Hint 2: what one more pick changes</summary>

You know for each document how similar it is to its closest picked neighbor. Now one more document is picked. Which similarities do you need to bring this up to date?

</details>

<details>
<summary>Hint 3: out of the game</summary>

A picked document must not win again. Which score guarantees this, whatever the others have?

</details>

## Explanation

The formula reads as if every remaining document had to be compared with every picked one, again and again. But a maximum can be kept up to date. For each document you store the similarity to its closest picked one. After a pick, only the similarities to the new document are needed, one matrix product. That is `n * k` comparisons in total, not `n * k * k / 2`.

The first pick needs care. There is no closest neighbor yet, and the second term is 0. Afterwards the maximum is taken over real similarities only, and it can be negative. If the 0 from the beginning stayed in the maximum, a document that points the other way would lose its bonus.

The method is greedy: it never takes a pick back. The best set of `k` documents would need a search over all sets, and nobody does that.

In practice, one lets a vector index fetch 20 to 100 candidates by similarity alone, and MMR chooses among those. LangChain calls these two numbers `fetch_k` and `k`, and has 0.5 as its default for $\lambda$. Exact copies are better removed before anything is stored.

## Afterwards

<details>
<summary>What does MMR weigh against each other?</summary>

The similarity of a document to the question, and its similarity to the closest document that was already picked.

</details>

<details>
<summary>How is the closest picked neighbor kept without comparing everything again?</summary>

By a running maximum. After each pick, only the similarities to the new document are computed.

</details>
