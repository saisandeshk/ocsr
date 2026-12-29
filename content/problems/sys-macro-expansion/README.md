---
name: sys-macro-expansion
title: MAX(i++, j) adds 1 twice (macros replace text)
tags: [C, preprocessor, text]
difficulty: Advanced
---

## Statement

Before the C compiler sees a line, the preprocessor has rewritten it. It knows no types, no values and no precedence. It replaces words by words. With `#define SQUARE(x) x * x`, the call `SQUARE(a + 1)` becomes `a + 1 * a + 1`, and that is `2a + 1`.

A macro is stored in a dictionary under its name:

- `"LIMIT": "10 + 1"` for `#define LIMIT 10 + 1`,
- `"MAX": (["a", "b"], "((a) > (b) ? (a) : (b))")` for `#define MAX(a, b) ((a) > (b) ? (a) : (b))`.

Write two functions. Both work on lists of *tokens*: words, numbers and signs.

- `arguments(left)` gets the tokens behind the name of a macro, beginning with its `(`. It returns the pair of the list of arguments, each a list of tokens, and what is left behind the matching `)`. Only commas that stand in no inner round brackets separate two arguments.
- `expand(text, macros)` returns the text after the preprocessor, its tokens joined with one blank.

This is how a macro is replaced:

1. Its arguments are expanded first, each on its own.
2. In a copy of its body, each parameter is replaced by its argument.
3. The result is searched again for macros. The macro that made it is not replaced in it. A name that was left alone for this reason is never replaced later, wherever it gets to.

### Example

```python
macros = {
    "SQUARE": (["x"], "x * x"),
    "MAX": (["a", "b"], "((a) > (b) ? (a) : (b))"),
    "LIMIT": "SQUARE(3)",
}
print(expand("y = SQUARE(a + 1);", macros))
print(expand("m = MAX(i++, LIMIT);", macros))
print(expand("n = n + n;", {"n": "(n + 1)"}))
```

```text output
y = a + 1 * a + 1 ;
m = ( ( i ++ ) > ( 3 * 3 ) ? ( i ++ ) : ( 3 * 3 ) ) ;
( n + 1 ) = ( n + 1 ) + ( n + 1 ) ;
```

In the second line, `i++` stands there twice, so a large `i` grows by 2.

### Rules

- The name of a macro with parameters is replaced only if a `(` follows in the same list of tokens. Without one it stays as it is.
- The brackets behind the name in its body, such as `SQUARE(3)` in `LIMIT`, are handled like those in the text.
- A macro with one parameter gets one argument, which may be empty: `F()`. The number of arguments always fits otherwise.
- The brackets of a call are always closed.
- `tokens` is in the starter. A string in quotation marks is a single token, and nothing in it is replaced.
- `macros` is not changed.

### Hints

<details>
<summary>Hint 1: count the brackets</summary>

Go through the tokens and keep the depth. A comma at depth 1 ends an argument, and the `)` that brings the depth to 0 ends the call.

</details>

<details>
<summary>Hint 2: who may be replaced here?</summary>

Give the function that does the work a set of names that are busy. For the result of `MAX`, it is the old set and `MAX`. For the arguments, it is the old set without it.

</details>

<details>
<summary>Hint 3: remember the refusal</summary>

A name that is busy is left alone. It may be an argument of another macro though, and its busy macro is over when the result is searched again. How can a token carry the note "never again" with it? It is only text, so a letter that occurs nowhere else can be put behind it.

</details>

## Theory

### Why a macro does not run forever

`#define n (n + 1)` would grow without an end if the new `n` were replaced again. The rule with the busy names stops it: inside of its own result a macro is switched off. Every search within a search switches off one more, and there are only so many macros. So it ends.

The second half of the rule, never to replace a refused name later, makes the result the same no matter how many macros it is passed through.

### The three classic mistakes

- *No brackets in the body.* `x * x` with `a + 1` gives `a + 1 * a + 1`. Each parameter belongs into round brackets, and so does the whole body.
- *An argument that does something.* It happens as often as the parameter occurs in the body. `MAX(i++, j)` adds 1 once or twice, depending on who is larger.
- *A semicolon at the end.* It is part of the body, and `if (c) M; else ...` no longer compiles.

## Explanation

The solution marks a refused name with a zero byte behind it, and takes all of them away at the end. A real preprocessor calls such a token *painted blue*.

The arguments are expanded before they are put in. It looks as if this were not needed, since the result is searched again in any case. It matters for `MAX(MAX(a, b), c)`: in the result, `MAX` is busy, so the inner one would stay as it is.

`gcc -E file.c` shows the text after this step. It is the first thing to look at when a macro behaves strangely.

Most uses of macros have a better tool today: `enum` or `const` for a number, and a small `static inline` function for `MAX`. A function computes each argument once and knows its type. What remains for macros is what no function can do: `assert` prints the text of its argument and the number of the line.

## Afterwards

<details>
<summary>What does SQUARE(a + 1) give with #define SQUARE(x) x * x, and how is the macro repaired?</summary>

`a + 1 * a + 1`, which is $2a + 1$. The repaired body is `((x) * (x))`, with brackets around each parameter and around the whole.

</details>

<details>
<summary>Why is MAX(i++, j) wrong even with all brackets in place?</summary>

The argument is put in as text at both places where the parameter stands. If `i` is the larger one, `i++` is done twice.

</details>

<details>
<summary>Why does #define n (n + 1) not run forever?</summary>

A macro is not replaced inside of its own result.

</details>
