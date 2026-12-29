---
name: types-subtyping
title: When may one type stand in for another? (subtyping and variance)
tags: [type systems, programming languages]
difficulty: Intermediate
---

## Statement

A function wants a record with the field `x`. Can it be given one with `x` and `y`? A sorting routine wants a function that compares two whole numbers. Will one do that compares any two numbers? And can a list of whole numbers be passed where a list of numbers is wanted? The answers are yes, yes and no, and all three follow from one question: can anything go wrong?

`a` is a *subtype* of `b`, written $a \le b$, if a value of the type `a` can be used wherever a `b` is expected. The types are:

- `"int"`, `"float"` and `"str"`. An `"int"` can be used as a `"float"`.
- `"any"`, the type of all values, and `"never"`, the type that has none. Each type lies between these two.
- A dictionary such as `{"x": "int", "y": "str"}`: a record with these fields, which can only be read. $a \le b$ if `a` has *at least* the fields of `b`, and each of these is a subtype of the one in `b`.
- `("->", s, t)`: a function from `s` to `t`. $(s_1 \to t_1) \le (s_2 \to t_2)$ if $s_2 \le s_1$ and $t_1 \le t_2$.
- `("list", t)`: a list that can be read and changed. It is a subtype only of itself and of `"any"`.

Types of different kinds are not subtypes of each other, except for `"any"` and `"never"`.

Write three functions.

- `is_subtype(a, b)` returns whether $a \le b$.
- `join(a, b)` returns the smallest type above both: $a \le j$, $b \le j$, and $j \le c$ for each other type $c$ above both. A checker needs it for `if ... then a else b`.
- `meet(a, b)` returns the largest type below both, in the same sense.

### Example

One function reads the field `x`, the other one reads `y`. What do you have to give to a function that may be either of them?

```python
f = ("->", {"x": "int"}, "int")
g = ("->", {"y": "str"}, "float")
print(join(f, g))
print(join({"x": "int", "y": "str"}, {"x": "float", "z": "str"}))
print(is_subtype(("->", "float", "str"), ("->", "int", "str")))
print(is_subtype(("list", "int"), ("list", "float")))
```

```text output
('->', {'x': 'int', 'y': 'str'}, 'float')
{'x': 'float'}
True
False
```

It needs a record with both fields. The *smallest* common type of two functions asks for *more* in its argument.

### Rules

- `join` of two types with nothing in common but `"any"` is `"any"`, and `meet` of two with nothing in common but `"never"` is `"never"`. This holds for two different list types, too.
- A field whose type becomes `"any"` or `"never"` stays in the record.
- The order of the fields in a record does not matter.
- The types that are passed in are not changed. The result may share parts with them.

### Hints

<details>
<summary>Hint 1: the argument of a function</summary>

Somebody expects a function that takes an `"int"`, and will call it with whole numbers. You hand over one that takes a `"float"`. Does it ever get something that it cannot work with? And the other way around?

</details>

<details>
<summary>Hint 2: first ask whether one lies above the other</summary>

If $a \le b$, the join is $b$ and the meet is $a$. This settles all plain types and equal lists. Only two records and two functions are left to look into.

</details>

<details>
<summary>Hint 3: two functions that need each other</summary>

For the join of two functions, the result has to be above both results, and the argument has to be below both arguments. So `join` calls `meet`, and `meet` calls `join`. Which fields does the join of two records have, and which the meet?

</details>

## Theory

### Why the argument turns around

Say $f$ stands in for a function of the type $s_2 \to t_2$. Whoever calls it knows only this type. So $f$ will be given values of $s_2$, and it takes $s_1$. This goes well if every $s_2$ is an $s_1$: $s_2 \le s_1$. What comes back is a $t_1$, and the caller uses it as a $t_2$: $t_1 \le t_2$. The value that goes in and the one that comes out move in opposite directions, and so do the two conditions.

One says that the result is *covariant* and the argument *contravariant*.

### Why a list has to match exactly

A list can be read, so its elements come out. A list can also be written to, so elements go in. The first demands $s \le t$ and the second $t \le s$. Together only $s = t$ is left. Take a list of `"int"` that is passed as a list of `"float"`:

```python
def add_half(numbers: list[float]) -> None:
    numbers.append(0.5)

counts: list[int] = [1, 2]
add_half(counts)  # a type checker refuses this line
```

Without the refusal, `counts` would hold 0.5, and all code that relies on whole numbers would be wrong, far away from the mistake.

## Explanation

`join` and `meet` are the same function seen in two mirrors: each `join` for a result stands beside a `meet` for an argument. For records, the join keeps the fields that *both* have, since one can rely only on those, and the meet has the fields that *any* of them has.

The first two questions of `join` do much of the work. They catch `"any"` and `"never"`, equal types, `"int"` with `"float"`, and records that contain each other.

Real languages have decided this differently. In Java, an array of `Integer` can be passed as an array of `Number`, and each write is checked while the program runs. It fails with an `ArrayStoreException` if the type is wrong. TypeScript allows the same and checks nothing. Python's checkers refuse it for `list` and allow it for `Sequence`, which has no methods that write.

## Afterwards

<details>
<summary>Where a function from int to str is expected, may you pass one from float to str? And one from int to any?</summary>

The first, yes: it takes whole numbers too. The second, no: the caller relies on getting a text.

</details>

<details>
<summary>Why is a list of int no subtype of a list of float, although each int can be used as a float?</summary>

Somebody could write 0.5 into it. The list would then hold something that its owner does not expect. For a list that can only be read, it would be fine.

</details>

<details>
<summary>Which fields does the smallest common type of two records have?</summary>

Those that both have, each with the smallest common type of the two.

</details>
