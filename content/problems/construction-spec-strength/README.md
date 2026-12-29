---
name: construction-spec-strength
title: May this function take the place of that one? (specifications)
tags: [software construction, specifications]
difficulty: Beginner
---

## Statement

You want to replace a function that fifty other places call. Its new version is faster, and does not behave the same in every case. Is that a problem? The code does not tell. What counts is what was *promised* to the callers, and whether the new promise covers it.

Such a promise is a *specification*. Here it is a pair of two functions, `(requires, ensures)`:

- `requires(x)` says whether the caller may pass `x` at all.
- `ensures(x, result)` says whether `result` is a right answer for `x`. There may be several right ones.

If `requires(x)` is false, nothing is promised. The function may return anything, or fail.

Write three functions.

- `broken(function, spec, inputs)` returns the list of the inputs for which the function breaks its promise.
- `can_replace(new, old, inputs, results)` returns whether the specification `new` can take the place of `old`. For each input for which `old` promises something, two things have to hold. `new` allows this input too, and every result that is right for `new` is also right for `old`. Try all given `inputs`, and for each of them all given `results`.
- `compare(a, b, inputs, results)` returns `"equal"` if each can replace the other, `"stronger"` if only `a` can replace `b`, `"weaker"` if only `b` can replace `a`, and `"neither"` otherwise.

### Example

Four promises of a function that looks for the number 7 in a list and returns its place:

```python
lists = [[7], [1, 7], [7, 7], [7, 1, 7], [1, 2], []]
places = [-1, 0, 1, 2]
there = lambda t: 7 in t
hit = lambda t, r: 0 <= r < len(t) and t[r] == 7
specs = {
    "any": (there, hit),
    "first": (there, lambda t, r: hit(t, r) and 7 not in t[:r]),
    "last": (there, lambda t, r: hit(t, r) and 7 not in t[r + 1 :]),
    "any or -1": (lambda t: True, lambda t, r: hit(t, r) if 7 in t else r == -1),
}
for a in specs:
    row = [compare(specs[a], specs[b], lists, places) for b in specs]
    print(a.ljust(10), *(word.ljust(8) for word in row))
print(broken(lambda t: t.index(7), specs["any or -1"], lists))
```

```text output
any        equal    weaker   weaker   weaker  
first      stronger equal    neither  neither 
last       stronger neither  equal    neither 
any or -1  stronger neither  neither  equal   
[[1, 2], []]
```

Whoever was promised "any" can be given "first". The other way around, a caller who relies on getting the first place would be surprised. Between "first" and "any or -1" neither can replace the other.

### Rules

- `broken` does not call the function for an input that `requires` does not allow.
- If the function raises an error for an allowed input, or if `ensures` fails with one because of the result, the promise is broken.
- `broken` keeps the order of the inputs. `inputs` may be a generator there. In the other two functions, `inputs` and `results` are lists.
- What `new` says about an input for which `old` promises nothing has no influence on `can_replace`.

### Hints

<details>
<summary>Hint 1: who relies on what?</summary>

A caller knows only the old specification. So the caller will pass any input that it allows, and will be content with any result that it calls right. What does the new function have to do with these inputs?

</details>

<details>
<summary>Hint 2: "every" as a search</summary>

"Every result that is right for `new` is right for `old`" is false as soon as you find one that is right for `new` and not for `old`.

</details>

<details>
<summary>Hint 3: two questions, four answers</summary>

`compare` asks `can_replace` in both directions. There are four combinations of the two answers, and each has its word.

</details>

## Theory

### Ask for less, promise more

Two sentences describe a stronger specification: it asks *less* of the caller, and it promises *more* about the result. "More" means that fewer results count as right. The directions are opposite, and that is what makes this hard to remember. The way out is to think of the caller each time.

There is a second way to say it. Take all functions that keep a specification. The stronger it is, the fewer they are. A specification that asks for the first place is kept only by functions that go from the front. "Any place" is kept by those and by many others.

So neither is better as such. A strong specification is good for those who call the function, and a weak one leaves freedom to those who write it. Whoever promises "the first place" cannot later search from both ends at once.

## Explanation

The loop in `can_replace` begins with the inputs that `old` allows, and skips all others. This is where one goes wrong most often, by demanding the same of all inputs.

In object-oriented programs, the same rule is known as the *substitution principle* of Barbara Liskov: an object of a subclass has to keep what the class has promised. Its methods may accept more and return something more exact, and not the other way around. For the types of a function alone, it is the rule of [subtyping](types-subtyping).

There is one trap that no rule helps against. If enough people use a function, some rely on what it *does* and not on what it promises. Python's dictionaries kept the order of their keys from version 3.6 on, as a side effect of a faster design. Programs began to rely on it, and version 3.7 made it a promise. It pays to write down what is *not* promised.

Trying all inputs works only for small sets of them. For the general case, one proves the two implications, or lets a program generate many inputs at random.

## Afterwards

<details>
<summary>When may a new specification take the place of an old one?</summary>

If it allows at least the inputs that the old one allows, and if for these every result that it calls right is right in the old one too.

</details>

<details>
<summary>What has a function to do for an input that its specification does not allow?</summary>

Anything. It may fail, return nonsense or run forever. The mistake is on the side of the caller.

</details>

<details>
<summary>Why not always give the strongest promise?</summary>

It ties the hands of whoever writes the function. What was promised once cannot be changed later without breaking somebody's program.

</details>
