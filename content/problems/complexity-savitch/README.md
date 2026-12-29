---
name: complexity-savitch
title: Find a way without marking where you were (Savitch's theorem)
tags: [complexity, memory, graphs]
difficulty: Advanced
---

## Statement

Does a way lead from one point of a graph to another? The usual search marks each point that it has seen. For a million points, that is a million marks. If the points are the possible states of a program or a puzzle, there may be far more of them than bytes in the memory. How little can one remember and still be sure of the answer?

Ask another question instead: is there a way with *at most $2^k$ steps* from $u$ to $v$? If so, it has a middle. Some point $m$ is reached from $u$ with at most $2^{k-1}$ steps, and $v$ from $m$ with at most $2^{k-1}$:

$$R_k(u, v) = \bigvee_{m=0}^{n-1} \big( R_{k-1}(u, m) \wedge R_{k-1}(m, v) \big) \qquad R_0(u, v) = (u = v) \vee (u \to v)$$

Try every point as the middle. Nothing has to be marked. All that is in memory is the chain of open questions, one for each level from $k$ down to 0.

The points are $0$ to $n - 1$, and the graph is a function: `edge(a, b)` says whether an edge leads from `a` to `b`. Write

- `reach(edge, n, u, v, k)`: a pair `(found, calls)`. `found` is $R_k(u, v)$ as `True` or `False`. `calls` says how many questions $R$ were asked in total, this one included.
- `connected(edge, n, u, v)`: the pair for the question whether there is a way of any length. It asks `reach` once, with the smallest $k \ge 0$ for which $2^k \ge n - 1$.

### Example

A chain in which an edge leads from each point to the next one. From the first to the last there is a way, and back there is none.

```python
chain = lambda a, b: b == a + 1
print(reach(chain, 5, 0, 4, 1), reach(chain, 5, 0, 4, 2))
for n in (3, 5, 9, 17):
    print(n, connected(chain, n, 0, n - 1), connected(chain, n, n - 1, 0))
```

```text output
(False, 8) (True, 35)
3 (True, 5) (False, 5)
5 (True, 35) (False, 43)
9 (True, 697) (False, 1111)
17 (True, 63923) (False, 111151)
```

With 17 points, five questions are open at most, and more than 100,000 are asked.

### Rules

- For $k \ge 1$, the middles are tried in the order 0, 1, 2 and so on. For each, the left half is asked first. The right half is asked only if the answer to the left one is yes. The first middle for which both are yes ends the search.
- For $k = 0$, no further question is asked: `calls` is 1.
- For $k \ge 1$, there is no shortcut, also not when $u = v$.
- No answer is stored for later, and no point is marked. The number of calls shows it.

### Hints

<details>
<summary>Hint 1: count while you ask</summary>

Begin with `calls = 1` for the question itself. Each half gives back an answer and a count. Where do you add the count of a half whose answer is no?

</details>

<details>
<summary>Hint 2: the smallest k</summary>

A way that visits no point twice has at most $n - 1$ steps. Start with $k = 0$ and raise it while $2^k < n - 1$. What does this give for a graph with a single point?

</details>

## Theory

### How much memory, and how much time?

At any moment, one question is open on each level. For each, the program keeps four numbers: $u$, $v$, $k$ and the middle that it is trying. There are $k + 1$ levels, with $k = \lceil \log_2 (n-1) \rceil$. For a million points, that is 21 levels with 4 numbers each: 84 numbers in place of a million marks. In bits, it is about $(\log_2 n)^2$.

The price is time. One question asks at most $2n$ others, one level below. So there can be $(2n)^k$ calls, which is about $n^{\log_2 n}$. For a million points this never ends. The search with marks needs one look at each edge.

| | marks | halves |
| --- | --- | --- |
| memory | $n$ bits | $(\log_2 n)^2$ bits |
| time | number of edges | up to $n^{\log_2 n}$ |

### What it says about guessing

Take a machine that may guess and uses $s$ cells of memory. Its possible states are the points of a graph with about $2^{cs}$ points, for some constant $c$. An edge is one step of the machine. It accepts if there is a way from the start to an accepting state.

The method above finds out without guessing, with about $(cs)^2$ cells. So guessing saves at most a square in memory: $\text{NSPACE}(s) \subseteq \text{SPACE}(s^2)$, for $s \ge \log n$. This was proved by Savitch in 1970. For *time*, nobody knows anything like it. Whether guessing saves more than a power there is the question of P and NP.

## Explanation

The idea is to use the same memory again. The left half is answered, one bit of it is kept, and its memory is free for the right half. Time cannot be used twice. That is the whole difference between the two.

If one stored the answers, the calls would shrink from $n^{\log_2 n}$ to about $n^3 \log_2 n$, and the memory would grow to $n^2$ entries for each level. One buys time with memory.

A tempting shortcut is to go step by step: "is there a neighbor $m$ of $u$ from which $v$ is reached with one step less?" It is correct, and has up to $n - 1$ open questions at once, so it needs more memory than the marks. Only the halving makes the chain short.

The same trick turns a game or a puzzle with an enormous number of positions into a short formula: "there is a middle $m$, such that for both halves …". This is how one shows that formulas with "for all" and "there is" are the hardest problems among all that can be solved with a reasonable amount of memory (PSPACE).

## Afterwards

<details>
<summary>How can one decide whether v can be reached from u without marking any point?</summary>

Ask whether there is a middle that is reached with half of the steps, and from which v is reached with the other half. Only one open question for each level has to be kept, about log n of them.

</details>

<details>
<summary>What does it cost?</summary>

Time: about n to the power of log n, because the same questions are asked again and again.

</details>

<details>
<summary>What does Savitch's theorem say about guessing?</summary>

That it saves at most a square in memory. For time, no such statement is known.

</details>
