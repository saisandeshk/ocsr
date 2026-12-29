---
name: theory-cyk
title: How many ways are there to read this sentence? (CYK parsing)
tags: [grammars, parsing, dynamic programming]
difficulty: Advanced
---

## Statement

"I saw the man with the telescope." Who has the telescope? The sentence has two structures, and so two meanings. A grammar says which structures there are. A parser has to find them, and their number can grow exponentially with the length of the sentence.

In a grammar in *Chomsky normal form*, a rule has one of two shapes: a symbol becomes two symbols, $A \to B\,C$, or it becomes one word, $A \to w$. Every context-free grammar can be brought into this form, except that the empty sentence is lost.

Then a piece of the sentence with several words that comes from $A$ has a rule $A \to B\,C$ at the top, and a place where it is cut in two: the left part comes from $B$, the right part from $C$. Let $N_{A}(i, j)$ be the number of trees with $A$ at the top for the words $i$ to $j - 1$:

$$N_A(i, i+1) = \begin{cases} 1 & \text{if } A \to w_i \text{ is a rule} \\ 0 & \text{if not} \end{cases} \qquad N_A(i, j) = \sum_{A \to B\,C}\ \sum_{k=i+1}^{j-1} N_B(i, k) \cdot N_C(k, j)$$

Write `count_trees(rules, start, words)`. `rules` is a list of tuples, `("S", "NP", "VP")` for $S \to NP\ VP$ and `("NP", "I")` for $NP \to$ I. `words` is a list of strings. The result is the number of trees with `start` at the top for the whole list.

### Example

First the sentence from above. Then more and more pieces like "with the telescope" are appended. Each of them can belong to the seeing or to any noun before it that is not closed yet.

```python
rules = [("S", "NP", "VP"), ("VP", "V", "NP"), ("VP", "VP", "PP"),
         ("PP", "P", "NP"), ("NP", "NP", "PP"), ("NP", "D", "N"),
         ("NP", "I"), ("V", "saw"), ("P", "with"), ("D", "the"),
         ("N", "man"), ("N", "telescope")]
words = "I saw the man".split()
more = "with the telescope".split()
print(count_trees(rules, "S", words + more), count_trees(rules, "S", more + words))
print([count_trees(rules, "S", words + n * more) for n in (0, 1, 2, 3, 4, 10, 20)])
```

```text output
2 0
[1, 2, 5, 14, 42, 58786, 24466267020]
```

The last sentence has 64 words and more than 24 billion trees.

### Rules

- No rule stands twice in the list. A tuple with two entries always has a word as its second one.
- The result is a whole number (`int`), and exact however large it is.
- 0 if there is no tree, and also if `words` is empty or has a word that no rule makes.
- The time may grow with the third power of the number of words, and not faster. 60 words have to be fast.
- `rules` and `words` are not changed.

### Hints

<details>
<summary>Hint 1: which pieces first?</summary>

The formula for a piece asks for shorter pieces only. So take all pieces with one word, then all with two, and so on. The answer is the entry for the whole sentence.

</details>

<details>
<summary>Hint 2: how to store the table</summary>

A dictionary with the key `(i, j, symbol)` will do. A `Counter` or a `defaultdict(int)` says 0 for what is not there.

</details>

<details>
<summary>Hint 3: four loops</summary>

Length of the piece, its start `i`, the cut `k`, and the rules with three entries. What is added, and to which entry?

</details>

## Theory

### Why nothing is counted twice, and nothing is missing

A tree over several words has one rule at its top and one cut. Two trees that differ there are different trees. If rule and cut are the same, every tree of the left part goes together with every tree of the right part, which makes the product. So the double sum goes over groups that do not overlap and together contain every tree.

### Many trees, small table

In the example, $n$ appended pieces give the *Catalan number* $C_{n+1} = \frac{1}{n+2}\binom{2n+2}{n+1}$, which grows almost like $4^n$. The table has $L^2/2$ pieces for a sentence of $L$ words, and each of them has fewer than $L$ cuts. So the work is about $L^3/6$ times the number of rules. The table does not list the trees. It counts them in groups.

## Explanation

The program is the formula, with the pieces in an order in which everything that is needed is there already. The name CYK comes from Cocke, Younger and Kasami, who found it in the 1960s independently of each other.

With other operations in place of plus and times, the same loops answer other questions. "Or" and "and" say whether there is a tree at all. If each rule has a probability, the sum of products is the probability of the sentence, and with the maximum in place of the sum one gets the best tree. For that, note for each entry which rule and which cut were the best, and walk back from the top.

A frequent mistake is a loop over the cuts that ends too early or too late: the left part needs at least one word, and so does the right part. Another one is to look for a tree with recursion and without a table. It finds the right number, but it does the work for each of the trees anew.

The parser of a programming language does not work like this. Its grammar is made so that each program has one tree, and that a look at the next word or two decides which rule is meant. Then the time grows only in proportion to the length.

## Afterwards

<details>
<summary>What does the table of CYK contain?</summary>

For each piece of the sentence and each symbol, whether (or in how many ways) the symbol can become that piece.

</details>

<details>
<summary>Why does one need the Chomsky normal form for it?</summary>

Because every rule makes exactly two parts, one cut is enough to describe how a piece is divided. With longer rules, there would be several cuts, and more work.

</details>

<details>
<summary>A sentence of 64 words can have billions of trees. Why can they be counted quickly?</summary>

They share their parts. For each piece the number is computed once, and there are only about n²/2 pieces with fewer than n cuts each.

</details>
