---
name: sys-c-declarations
title: Start at the name, and read outward (declarations in C)
tags: [C, types, parsing]
difficulty: Advanced
---

## Statement

`void (*signal(int, void (*)(int)))(int);` declares one function. C writes a type *around* the name, in the way in which the name is used: `int *p[3]` means that `*p[i]` is an `int`. So one starts at the name, goes right as long as there is something, then left, and out of the round brackets.

A type is one of

| type | in words |
| --- | --- |
| `"int"`, `"const char"`, ... | one or more of the words in `WORDS` |
| `("pointer", kind)` | pointer to `kind` |
| `("array", 3, kind)` | array of 3 `kind` |
| `("function", [a, b], kind)` | function that takes `a` and `b` and returns `kind` |

Write two functions.

- `write(name, kind)` returns the declaration, without a semicolon.
- `read(declaration)` returns the pair `(name, kind)`.

Start with `write`. It builds the text from the inside: at first there is the name alone. For each layer of the type, from the outermost one on, something is put in front of the text or behind it, and at the end the plain type comes in front.

### Example

```python
print(read("int *p[3]"))
print(read("int (*q)[3]"))
print(write("f", ("array", 4, ("pointer", ("function", ["int"], "int")))))
name, kind = read("void (*signal(int number, void (*handler)(int)))(int)")
print(write(name, kind))
print(say(kind[2]))
```

```text output
('p', ('array', 3, ('pointer', 'int')))
('q', ('pointer', ('array', 3, 'int')))
int (*f[4])(int)
void (*signal(int, void (*)(int)))(int)
pointer to function (int) returning void
```

`p` holds three pointers, and `q` is a single one. The round brackets make the whole difference.

### Rules

- `[3]` and `(int)` behind the name bind more tightly than `*` in front of it. `write` uses round brackets only where they are needed: where something is put behind a text that begins with a `*`.
- `write` puts one blank between the plain type and the rest, none if there is no rest, none behind `*`, and `", "` between parameters. `write("", kind)` gives a type without a name, like `void (*)(int)`.
- Parameters are types. `write` gives them no names. `read` accepts names there and leaves them out.
- A function without parameters has an empty list, and is written `(void)`.
- The text that `read` gets is correct, and has any number of blanks between its parts. An array has a length, and `const` stands only in front of the plain type.
- The words of a plain type are joined with one blank: `"unsigned  long"` gives `"unsigned long"`. No name is one of the `WORDS`.
- `tokens`, `WORDS` and `say` are in the starter.

### Hints

<details>
<summary>Hint 1: which layer comes first?</summary>

In `("array", 4, ("pointer", ...))` the outermost layer is the array, and in the text it stands right behind the name. So `write` goes through the type from the outside to the inside, and the text grows from the inside to the outside.

</details>

<details>
<summary>Hint 2: the inner part cannot know its type yet</summary>

When you have read `(*q)`, you know "pointer to", but not to what: `[3]` and `int` come later. Let the function that reads this part return something that waits for the rest, for example a function from a type to a type. Or return a list of layers that are applied at the end.

</details>

<details>
<summary>Hint 3: a round bracket has two meanings</summary>

`(` begins either a list of parameters or a group. Look at the token behind it: a list begins with one of the `WORDS`, and a group never does.

</details>

## Theory

### A declaration is an expression

The rule behind the notation is short: *a declaration shows how the name is used, and what comes out then*. `int (*f[4])(int)` says that `(*f[2])(7)` is an `int`. The operators bind in a declaration as they bind in an expression, with those behind the name first. This is why `*p[3]` is `*(p[3])`, so that `p` has to be the array.

Seen from the name, the operations that are done first are the outermost layers of the type. That is the reason why reading goes from the inside to the outside, and why a parser has to finish the inner part before it knows what it is about.

## Explanation

`declarator` in the solution returns a function that is still missing the type from the left. The stars are applied first, then the brackets behind the name from the right to the left, and then the group in the middle, which stands closest to the name. Each of these lines is the opposite of one in `write`.

The test that says most is the round trip: write a random type, read it, and the same type has to come out.

Compilers have to do more. They need to know which names are types, because a `typedef` adds new ones. `(a)*b` is a cast of `*b` or a product, depending on what `a` is. That is why a C parser asks the table of names in the middle of its work.

Later languages have turned the notation around. Go writes `[3]*int`, and Rust `[*const i32; 3]`, both from the left to the right. In C, the usual way out is a `typedef` for the inner part: with `typedef void (*handler)(int);` the line above becomes `handler signal(int, handler);`. The program `cdecl` does what `read` and `say` do here.

## Afterwards

<details>
<summary>What is the difference between int *p[3] and int (*p)[3]?</summary>

The first is an array of three pointers to `int`. The second is one pointer to an array of three `int`. What stands behind the name binds more tightly than the star.

</details>

<details>
<summary>In which order do you read a declaration in C?</summary>

Start at the name, go right through `[]` and `()`, then left through the stars, leave the round brackets, and begin again on the right. The plain type on the left comes last.

</details>
