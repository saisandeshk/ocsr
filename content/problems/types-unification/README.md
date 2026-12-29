---
name: types-unification
title: Two half-known types that have to be the same (unification)
tags: [type systems, logic]
difficulty: Advanced
---

## Statement

In `let xs = []`, a compiler knows that `xs` is a list, and not yet of what. It writes `list 'a`, with a *variable* `'a` for the unknown part. Further down stands `xs` where a list of whole numbers is needed. Then `list 'a` and `list int` have to be the same, so `'a` is `int`. To solve such equations is called *unification*. All type inference is built on it, and so is the language Prolog.

A type is

- a variable, a text that begins with a quote: `"'a"`,
- a plain type, any other text: `"int"`, `"bool"`,
- or a tuple of a name and one or more types: `("list", "'a")`, `("->", "int", "'b")`, `("pair", "'a", "'a")`.

Write two functions.

- `replace(type_, found)` returns the type in which each variable that is a key of the dictionary `found` is replaced by its value. What was put in is not looked at again.
- `unify(equations)` gets a list of pairs of types. It returns a dictionary $\sigma$ from variables to types that makes both sides of each pair the same: $\sigma(a) = \sigma(b)$. If there is none, it raises a `TypeError`.

Often there are many solutions. `list 'a` and `list 'b` become the same if both variables are `int`, but nobody has asked for `int`. The answer has to be the *most general* one: every other solution comes from it by replacing more variables. Here that is $\{\text{'a} \mapsto \text{'b}\}$, or the other way around.

`is_variable(type_)` and `variables(type_)` are given.

### Example

```python
f = ("->", "'a", ("list", "'a"))
g = ("->", ("pair", "int", "'b"), "'c")
found = unify([(f, g)])
print(found["'a"])
print(found["'c"])
print(replace(f, found) == replace(g, found))
try:
    unify([("'a", ("list", "'a"))])
except TypeError:
    print("no type is a list of itself")
```

```text output
('pair', 'int', "'b")
('list', ('pair', 'int', "'b"))
True
no type is a list of itself
```

`'b` stays open: nothing says what it is.

### Rules

- No variable that is a key of the result occurs in any of its values. So one call of `replace` is enough.
- A variable that is not decided is no key. For an equation such as `'a = 'a` the result is empty.
- If two variables are to be the same and neither is decided, it is up to you which one is replaced by the other.
- Two tuples can become the same only if they have the same name and the same number of parts.
- An equation that would need a type that contains itself has no solution.
- The list that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: which cases are there?</summary>

Take one equation. Both sides may be the same already. One side may be a variable. Both may be tuples, and then their parts give new equations. What is left has no solution.

</details>

<details>
<summary>Hint 2: what is known already</summary>

Before you look at an equation, call `replace` on both sides with what was found so far. Then no variable that has a value is ever seen again.

</details>

<details>
<summary>Hint 3: a new value changes the old ones</summary>

You know `'a` is `list 'b`, and now you find that `'b` is `int`. What has to happen to the value of `'a`, so that the first rule holds?

</details>

## Theory

### Why it ends

It is not clear at once that this comes to an end, since taking apart one equation makes several new ones. But look at two numbers. Each time a variable gets a value, it disappears from everything that is still to do, so the number of open variables falls. In between, each step takes away the outer name from two tuples and adds nothing. So there can be only finitely many steps until the next variable falls, and only finitely many variables.

This argument needs the check that the variable does not occur in its own value. With $\text{'a} = \text{list 'a}$, replacing `'a` would bring in a new `'a` each time, and the process would never end. The check is called the *occurs check*.

### Why it is the most general one

Every step keeps all solutions. Whatever solves $(s_1 \to t_1) = (s_2 \to t_2)$ solves $s_1 = s_2$ and $t_1 = t_2$, and the other way around. And whatever solves $\text{'a} = t$ has the same value for `'a` as for $t$, so replacing one by the other changes nothing for it. At no point is a choice made that some solution would contradict.

## Explanation

The three rounds of `replace` are the heart of it. Both sides are brought up to date first, so a variable that shows up now has no value yet. The new value has no known variable in it, for the same reason. And the old values are brought up to date with the new one. This keeps the first rule true after each step.

The exchange of `a` and `b` means that only one case with a variable has to be written.

Compilers do not copy types like this. A variable is an object there with a field for its value, and to unify two of them means to set one pointer. That is much faster, with the same result. Prolog leaves out the occurs check unless it is asked for, because it costs time in each step, and accepts that `X = f(X)` gives an endless term.

The answer can be large. With $x_1 = (x_0, x_0)$, $x_2 = (x_1, x_1)$ and so on, the type for $x_n$ has $2^n$ leaves. The equations have only $n$ lines.

## Afterwards

<details>
<summary>What does the most general solution of an equation between types mean?</summary>

It fixes only what the equations force. Every other solution comes from it by replacing more variables.

</details>

<details>
<summary>Why does 'a = list 'a have no solution?</summary>

The right side is always larger than the left one, whatever 'a is. Without the check for this case, replacing would never end.

</details>

<details>
<summary>What do you do with an equation between two function types?</summary>

Take it apart: one equation for the arguments and one for the results. If the outer names differ, there is no solution.

</details>
