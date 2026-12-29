---
name: logic-opposite
title: What is the opposite of "everybody knows somebody"? (negating quantifiers)
tags: [logic, quantifiers, recursion]
difficulty: Intermediate
---

## Statement

"Every server has a backup that is never offline." To show that this is false, what do you have to find? Not a world without backups. One server is enough, and all of its backups have to be offline at some time. Finding the opposite of such a sentence is the first step of every proof by contradiction, and of every bug report. There is a mechanical way to do it: move the "not" from the outside to the inside, one word at a time.

A formula is one of these. A *fact* has the name of a relation and then one or more variables.

| written | true if |
| --- | --- |
| `("knows", "x", "y")` | the relation `knows` holds for the values of `x` and `y` |
| `("not", a)` | `a` is false |
| `("and", a, b)`, `("or", a, b)` | both are true, at least one is true |
| `("if", a, b)` | `a` is false or `b` is true |
| `("all", x, a)` | `a` is true for every thing that `x` can be |
| `("some", x, a)` | `a` is true for at least one of them |

Write two functions.

- `holds(formula, things, facts)` returns whether the formula is true. `things` is a list of everything that a variable can be. `facts` is a dictionary from the name of each relation to the set of tuples for which it holds.
- `negate(formula)` returns a formula that is true exactly when the given one is false. In the result, `"not"` stands directly before a fact and nowhere else, and `"if"` does not occur.

### Example

Ana knows Ben, Ben knows Ana and Cem, and Cem knows Ben. Each of them knows somebody. But is there somebody whom everybody knows?

```python
people = ["Ana", "Ben", "Cem"]
facts = {"knows": {("Ana", "Ben"), ("Ben", "Ana"), ("Ben", "Cem"), ("Cem", "Ben")}}
each = ("all", "x", ("some", "y", ("knows", "x", "y")))
star = ("some", "y", ("all", "x", ("knows", "x", "y")))
print(holds(each, people, facts), holds(star, people, facts))
print(negate(star))
print(holds(negate(star), people, facts))
print(negate(("all", "x", ("if", ("late", "x"), ("sorry", "x")))))
```

```text output
True False
('all', 'y', ('some', 'x', ('not', ('knows', 'x', 'y'))))
True
('some', 'x', ('and', ('late', 'x'), ('not', ('sorry', 'x'))))
```

The last line is the opposite of "whoever is late says sorry": somebody is late and does not say sorry.

### Rules

- Every variable of a fact belongs to an `"all"` or a `"some"` around it. If several of these around it have the same variable, the innermost one counts.
- If `things` is empty, every `"all"` is true and every `"some"` is false.
- No relation is named `"not"`, `"and"`, `"or"`, `"if"`, `"all"` or `"some"`.
- `negate` keeps the order of the two parts of a formula and the names of the variables: the opposite of `("and", a, b)` is the opposite of `a`, `"or"`, the opposite of `b`.
- Two `"not"` in a row cancel each other. In `("not", a)`, the part `a` may be any formula, and the result still has to follow the rule about `"not"`.

### Hints

<details>
<summary>Hint 1: who is x at the moment?</summary>

`holds` needs to know which thing each variable stands for. Give an inner function a dictionary for that. For `"all"`, go through all things and ask for the body with one more entry.

</details>

<details>
<summary>Hint 2: what does "not" do to each word?</summary>

"Not both" means that one of them is false. "Not at least one" means that both are false. What is the opposite of "for all", and what of "if"? The last one has a single case in which it is false.

</details>

<details>
<summary>Hint 3: two tasks at once</summary>

The opposite of `("if", a, b)` contains `a` itself and not its opposite. But `a` may have an `"if"` or a `"not"` inside that has to go as well. So you need a function that does either: bring a formula into this form, or its opposite. A second argument can say which.

</details>

## Theory

### Four rules

Each rule says in what cases a sentence fails.

$$\begin{aligned}
\neg(a \wedge b) &= \neg a \vee \neg b & \neg\, \forall x\, a &= \exists x\, \neg a \\
\neg(a \vee b) &= \neg a \wedge \neg b & \neg\, \exists x\, a &= \forall x\, \neg a
\end{aligned}$$

The right side is the left side for many things at once. "For all" is a long "and" over all things, and "there is" is a long "or". So the rules on the left, De Morgan's laws, already contain those on the right.

For "if" one uses $a \rightarrow b = \neg a \vee b$. Its opposite is $a \wedge \neg b$, a sentence without any "if". The opposite of "if it rains, I stay" is not "if it rains, I go". It is "it rains and I go".

### The order of "all" and "some"

$\forall x\, \exists y$ allows another $y$ for each $x$. $\exists y\, \forall x$ asks for one $y$ that does for all. The second implies the first, and not the other way around. In the example, everybody knows somebody, and nobody is known by all: Ben does not know himself.

### Empty worlds

"All of my unicorns are pink" is true. Its opposite says that there is a unicorn that is not pink, and there is none. Whoever wants "all" to be false for an empty list has to give up the rule for the opposite.

## Explanation

The formula that `negate` returns has the same shape as the one it was given. Only the words change, and at the leaves a "not" appears or disappears. So one can read it like the original, and look for what it describes.

A frequent mistake is to turn "all" into "none": the opposite of "all tests pass" is "some test fails". The other one is to stop at the first word, and to write "there is a server without a backup that is never offline". That can be read in two ways, and the program has to decide for one.

`all(...)` and `any(...)` of Python follow the same rules: `not all(p(x) for x in xs)` equals `any(not p(x) for x in xs)`, for empty lists too. SQL has only `EXISTS`. "Every customer has paid all bills" has to be written there as "there is no customer for whom there is a bill that is not paid".

Bringing the "not" to the facts is the first step in every program that proves theorems. What comes out is called the *negation normal form*.

## Afterwards

<details>
<summary>What is the opposite of "for every ε there is a δ such that …"?</summary>

There is an ε such that for every δ the rest is false. Each "every" becomes "there is" and the other way around, and at the end the condition is denied.

</details>

<details>
<summary>What is the opposite of "if P, then Q"?</summary>

"P and not Q". It is the one case in which the promise is broken, and it has no "if" in it.

</details>

<details>
<summary>Is "all elements of an empty list are even" true?</summary>

Yes. Its opposite would need an element that is odd, and there is none.

</details>
