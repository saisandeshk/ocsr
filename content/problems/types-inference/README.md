---
name: types-inference
title: Types that nobody wrote down (type inference, Hindley-Milner)
tags: [type systems, programming languages]
difficulty: Mastery
---

## Statement

In OCaml or Haskell one writes `compose f g x = f (g x)` and no type at all. The compiler answers that this takes a function from `'a` to `'b`, one from `'c` to `'a`, and a `'c`, and gives a `'b`. It has found the most general type there is, from nothing but the way the names are used.

The language is that of the [type checker](types-checker), with one difference: a function no longer says what its argument is.

| expression | meaning |
| --- | --- |
| `3`, `True`, `"x"` | a whole number, a truth value, the value of a name |
| `("fn", "x", body)` | a function with one argument |
| `("call", f, a)` | the function `f` with the argument `a` |
| `("if", c, a, b)` | `a` if `c` is true, otherwise `b` |
| `("let", "x", value, body)` | `body`, in which `x` stands for `value` |

Write `infer(expr, names)`, which returns the most general type, or raises a `TypeError` if there is none. Where a type is not known yet, put a fresh variable, and write down which types have to be the same:

- `fn`: the argument gets a fresh variable $\alpha$, and the function has the type $\alpha \to$ the type of the body.
- `call`: the result gets a fresh variable $\beta$, and the type of `f` has to be (type of `a`) $\to \beta$.
- `if`: the condition has to be `"bool"`, and both branches the same.
- `let`: this is the special one. Solve the equations found so far, and look at the type of `value`. A variable in it that occurs in the type of no name from outside is *general*. At each use of `x` in the body, every general variable is replaced by a fresh one. So `x` can have another type at each use.

`names` contains the types of the names that are known, such as `"head"` with `("->", ("list", "'a"), "'a")`. All variables in these are general. The types look as in [unification](types-unification), and `replace`, `unify` and `variables` come from there. `tidy(type_)` is given and calls the variables of the result `'a`, `'b` and so on.

### Example

The same function `f`, once as a name of a `let` and once as an argument.

```python
names = {"pair": ("->", "'a", ("->", "'b", ("pair", "'a", "'b")))}
compose = ("fn", "f", ("fn", "g", ("fn", "x", ("call", "f", ("call", "g", "x")))))
print(infer(compose, names))
use = ("call", ("call", "pair", ("call", "f", 1)), ("call", "f", True))
print(infer(("let", "f", ("fn", "x", "x"), use), names))
try:
    infer(("call", ("fn", "f", use), ("fn", "x", "x")), names)
except TypeError:
    print("refused")
```

```text output
('->', ('->', "'a", "'b"), ('->', ('->', "'c", "'a"), ('->', "'c", "'b")))
('pair', 'int', 'bool')
refused
```

Both programs would do the same when they run. The first gets a type and the second does not.

### Rules

- In Python `True` is also an `int`. Here its type is `"bool"`.
- A name that is not known raises a `TypeError`.
- An inner name hides an outer one with the same name, inside the body only. The `value` of a `let` does not see the new name.
- Every part is checked, also the `value` of a `let` that nobody uses.
- The result went through `tidy`.
- The names in `names` have no variables with digits, such as `"'0"`, so those are free for your fresh ones. `names` and the expression are not changed.

### Hints

<details>
<summary>Hint 1: one list of equations</summary>

An inner function `visit(expr, scope)` returns a type that may contain open variables, and appends to one list of equations for the whole expression. When it is done, one `unify` solves them all, and `replace` puts the answer into the type.

</details>

<details>
<summary>Hint 2: what one has to know of a name</summary>

A type alone is not enough. For each name in the scope, keep the set of its general variables beside the type. For the argument of a function this set is empty. What do you do with the pair when the name is used?

</details>

<details>
<summary>Hint 3: which variables are general?</summary>

In `fn x: let y = x in y`, the type of `y` is the variable of `x`. It is not free to choose, since `x` has only one type. So collect the variables of all types in the scope, without their general ones, and take them away. Both the type of the value and the types in the scope have to go through `replace` with what the equations say so far, before you compare.

</details>

## Theory

### Why a let is not a call

One could take `let x = value in body` for a call of `fn x: body` with `value`. When it runs, there is no difference. For the types there is one. The body of a function is checked without knowing which argument will come, so its argument has *one* unknown type, and all uses have to agree on it. For a `let`, the value stands there and has a type already. If this type holds for every `'a`, it may be used once for `int` and once for `bool`.

Why not allow the same for arguments? One can, but then nobody has to find the types any more: for a system in which arguments may be as general as that, it is undecidable whether an expression has a type. What Hindley and Milner found is a border at which everything can still be inferred.

### What goes wrong if one frees too much

Take `fn x: let y = x in y`, and count the variable of `y` as general. Then each use of `y` gets a fresh one, and the function has the type `'a -> 'b`. With that, `f(3)` could be used as a truth value or as a function. The checker would have made a promise that does not hold.

## Explanation

The expression is walked once. Everything that one learns about a type later is an equation, and no type that was given out earlier has to be changed. That is why `visit` can return a variable for the argument of a function long before anybody knows what it is.

The step at the `let` is the only one that needs an answer in the middle of the way. It solves all equations so far again, which is slow for long programs. Compilers keep the variables as objects and set them as they go, and mark each with the depth of the `let` in which it was made. Then they see at once which are general.

A language with variables that can be changed needs one more rule. An empty box of the type `box 'a` must not be general: one use could put a number in, and another take a truth value out. ML generalizes only values that are written down as such, for example a function, and not the result of a call.

In practice, inference is about as fast as reading the program. In the worst case it is not. In a chain in which each line is the pair of the line before with itself, the type doubles each time, and the program with 30 lines has a type with a billion parts.

## Afterwards

<details>
<summary>How can a compiler find the type of an argument that nobody has written down?</summary>

It gives it a variable, and each use of the argument gives an equation. Solving the equations gives the most general type.

</details>

<details>
<summary>Why may a name of a let be used with two types, and the argument of a function not?</summary>

The value of the let is known, so its type was found before the body is looked at, and may hold for every 'a. The argument is unknown, and all of its uses have to agree on one type.

</details>

<details>
<summary>Which variables may be made general at a let?</summary>

Those that occur in no type of a name from outside. The others belong to an argument that has only one type.

</details>
