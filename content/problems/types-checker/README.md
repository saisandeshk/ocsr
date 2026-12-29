---
name: types-checker
title: Find the mistake before the program runs (type checker)
tags: [type systems, programming languages]
difficulty: Beginner
---

## Statement

`1 + true` has no meaning. A test finds such a mistake if it happens to run that line. A type checker finds it in every line, without running any. It asks of each expression only what *kind* of value it gives, and finds that out from the kinds of its parts.

You will write one for a small language. Its expressions are:

| expression | meaning |
| --- | --- |
| `3`, `True` | a whole number, a truth value |
| `"x"` | the value of the name `x` |
| `("+", a, b)`, `("<", a, b)` | the sum, and whether `a` is less than `b` |
| `("if", c, a, b)` | `a` if `c` is true, otherwise `b` |
| `("fn", "x", t, body)` | a function with one argument `x` of the type `t` |
| `("call", f, a)` | the function `f` with the argument `a` |
| `("let", "x", value, body)` | `body`, in which `x` stands for `value` |

A type is `"int"`, `"bool"`, or `("->", s, t)` for a function that takes an `s` and gives a `t`.

Write `type_of(expr, names)`. `names` is a dictionary with the types of the names that are known. It returns the type of the expression, or raises a `TypeError` if one of these demands is not met:

- `+` and `<` need two `"int"`. A sum is an `"int"`, a comparison is a `"bool"`.
- The condition of an `if` is a `"bool"`. Both branches have the same type, and that is the type of the whole.
- A call needs a function, and the type of the argument is exactly the one that the function takes. The call has the type of the result.
- A name has to be known.

### Example

The last expression would run without any problem, and gets no type all the same.

```python
expressions = [
    ("fn", "x", "int", ("<", "x", 10)),
    ("let", "f", ("fn", "x", "int", ("+", "x", 1)), ("call", "f", 41)),
    ("call", ("fn", "x", "int", "x"), True),
    ("if", True, 1, False),
]
for expr in expressions:
    try:
        print(type_of(expr, {}))
    except TypeError:
        print("refused")
```

```text output
('->', 'int', 'bool')
int
refused
refused
```

### Rules

- In Python `True` is also an `int`. In this language it is not.
- `body` sees all names from outside, and `x` in addition. If there was an `x` before, the new one hides it inside `body`, and only there.
- The `value` of a `let` does not see the new `x`.
- Every part is checked, also the branch that is never taken and a value that nobody uses.
- What the `TypeError` says is up to you. `names` is not changed.
- An expression has one of the forms in the table, with the right number of parts.

### Hints

<details>
<summary>Hint 1: who knows the type of the parts?</summary>

The type of `("+", a, b)` depends on the types of `a` and `b`, and these are expressions as well. Which function finds them?

</details>

<details>
<summary>Hint 2: names that hold only inside</summary>

`{**names, x: t}` is a new dictionary with one more entry. If you give it to the body, nothing has to be taken out again afterwards.

</details>

<details>
<summary>Hint 3: the function in a call</summary>

First find the type of `f`. It may be a text such as `"int"`, and then there is nothing to call. If it is a tuple, the argument has to match its second part.

</details>

## Theory

### What the answer promises

If an expression has a type, then no run of it ever gets stuck at an operation that has no meaning for its values. The reason is an induction over the expression. If `a` has the type `"int"`, running it gives a whole number. If `b` does too, `+` gets two whole numbers, and the result is one again, as the rule for `+` says. Each rule of the checker is one such step.

The promise has a price: the checker also refuses programs that would run well. `if True then 1 else False` always gives 1. But a checker that accepts it would have to know how conditions turn out, and in general nobody can compute that without running the program. So it asks for something stronger that it can check: whatever the condition says, the type is the same.

## Explanation

The function has one case for each form of an expression, and calls itself for the parts. The types flow from the leaves to the root. Nothing has to be guessed, because each `fn` says the type of its argument. Without this note the checker would have to [find it out from the body](types-inference).

The order of the first two questions matters: `isinstance(True, int)` is true in Python, so the question for `bool` has to come first.

A function is checked once, at the place where it is written, for all arguments that it will ever get. Running it could show the mistake only for the arguments that were tried.

Checkers for large languages have the same structure with more cases. What makes them long is less the number of types than good messages: where the mistake is, and what was expected there and why.

## Afterwards

<details>
<summary>What does it mean for a type system to be sound?</summary>

If the checker accepts a program, no run of it gets stuck at an operation that its values do not fit.

</details>

<details>
<summary>Why does a type checker refuse some programs that would run without a problem?</summary>

It does not know which way a condition goes, and in general nobody can compute that. So it demands something that holds in both cases.

</details>

<details>
<summary>How does a type checker treat a function: once, or at each call?</summary>

Its body is checked once, with the type of the argument in place of a value. A call only compares the type of the argument with the one that the function takes.

</details>
