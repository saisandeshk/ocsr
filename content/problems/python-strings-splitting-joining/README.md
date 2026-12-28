---
name: python-strings-splitting-joining
title: What strip really takes away
tags: [python, strings, parsing]
difficulty: Beginner
---

## Statement

`"python.ipynb".rstrip(".ipynb")` returns `"pytho"`. `rstrip`, `lstrip` and `strip` take a *set of letters*, and go on as long as the letter at the end is one of them. The ending is gone, and then the `n` before it goes too. For most names nothing happens, so the mistake can live for years.

Three small tasks from everyday work, in each of which the first method that comes to mind does something else than its name says. Write

- `without_ending(name, *endings)`: the name without the longest of the endings that it has.
- `file_line(line)`: a line of a listing holds a size, a date and a name, with any number of blanks between them. Return `(size, date, name)`, with the size as an `int`. The name may contain blanks itself.
- `read_settings(text)`: a dictionary from lines such as `path = /data/raw`. The key stands before the *first* `=`, the value behind it, and both are texts without blanks around them.

### Example

```python
print("python.ipynb".rstrip(".ipynb"), without_ending("python.ipynb", ".ipynb"))
print(without_ending("photos.tar.gz", ".gz", ".tar.gz", ".zip"))
print(file_line("   1024  2026-03-01  my first  try.txt"))
print(read_settings("""
# where the data lies
source = https://example.org/get?id=7
name =
"""))
```

```text output
pytho python
photos
(1024, '2026-03-01', 'my first  try.txt')
{'source': 'https://example.org/get?id=7', 'name': ''}
```

### Rules

- An ending is removed once: `"a.gz.gz"` becomes `"a.gz"`. A name that has none of the endings, or that is nothing but the ending, such as `".zip"`, stays as it is.
- In `file_line`, blanks *inside* the name stay as they are. Blanks and line breaks at both ends of the line do not count.
- In `read_settings`, lines that are empty or hold only blanks are left out, and so are lines whose first letter is a `#`, also with blanks before it. If a key comes twice, the last value counts. A value can be empty.
- Any other line without a `=` is an error: raise a `ValueError` whose text contains the number of the line, counted from 1.

### Hints

<details>
<summary>Hint 1: the ending</summary>

`endswith` asks for a whole text, not for letters. `removesuffix` takes away exactly this text, once. Which of several endings has to be tried first?

</details>

<details>
<summary>Hint 2: only two cuts</summary>

`split()` without an argument cuts at any run of blanks. With `maxsplit`, it stops after so many cuts and leaves the rest alone.

</details>

<details>
<summary>Hint 3: the first sign only</summary>

`line.partition("=")` always returns three parts: what stands before the first `=`, the sign itself, and all that follows. If there is no sign, the second part is empty.

</details>

## Explanation

These calls are often mixed up:

| call | what it does |
| --- | --- |
| `s.rstrip(".ipynb")` | takes letters off the end as long as they are among `. i p y n b` |
| `s.removesuffix(".ipynb")` | takes this text away, once, if it stands at the end |
| `s.split()` | cuts at runs of any blanks, ignores those at the ends |
| `s.split(" ")` | cuts at *each* single blank: `"a  b"` gives `["a", "", "b"]` |
| `s.split("=")` | cuts at each sign, also at those inside a value |
| `s.partition("=")` | cuts at the first one, and always gives three parts |

`"".split()` is an empty list, and `"".split(" ")` is a list with one empty text. So a count of words with the second one finds a word where there is none.

For real settings files there are readers that also know about quotes and sections: `configparser`, `tomllib`, `json`. For paths there is `pathlib`. `Path("photos.tar.gz").stem` is `"photos.tar"`, because it takes only the last ending off.

The number of the line in the error costs nothing here and saves whoever gets it a long search.

## Afterwards

<details>
<summary>What does <code>"report.csv".rstrip(".csv")</code> take away?</summary>

All letters at the end that are a dot, a `c`, an `s` or a `v`, however many. Here that is `.csv`, and the result is right by luck. From `"basics.csv"`, it also takes the `cs` before the ending.

</details>

<details>
<summary>What is the difference between <code>split()</code> and <code>split(" ")</code>?</summary>

Without an argument, any run of blanks, tabs and line breaks is one cut, and those at the ends do not count. With `" "`, each single blank is a cut, so two blanks in a row leave an empty text between them.

</details>

<details>
<summary>How do you cut a line only at its first <code>=</code>?</summary>

With `partition("=")`, or with `split("=", 1)`. The first always gives three parts, also when there is no sign.

</details>
