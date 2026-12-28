---
name: agentic-truncate-tool-output
title: Ten thousand lines, and room for fifty. What do you cut?
tags: [agents, tools]
difficulty: Intermediate
---

## Statement

An agent runs the tests of a project, and gets back ten thousand lines. They do not fit into what the model can read, and they would push out everything that it knows about its task. The usual remedy is `text[:4000]`. With it, the model sees that 400 tests have begun, and not the one line at the end that says which one failed.

Write `shorten(text, most, width=200)`. It returns a text with at most `most` characters.

1. If the text is short enough, it is returned as it is.
2. Otherwise, every line that is longer than `width` is cut to its first `width - 1` characters and the sign `…`. If the text is short enough now, that is the result.
3. If it is still too long, lines are taken out in the middle, and in their place stands one line: `[… 9950 lines left out …]`, with their number. As many lines as fit are kept in this way: first from the beginning, as long as they need no more than a quarter of `most`, together with their line breaks. Then from the end, as many as still fit.

### Example

A run of tests with 1,000 lines. The end says what counts.

```python
log = "\n".join(["collected 996 items"]
                + [f"test {i:03} ... ok" for i in range(996)]
                + ["test 996 ... FAILED", "expected 3, got 4", "1 failed"])
print(shorten(log, 220))
print(len(shorten(log, 220)))
print(shorten("a" * 50 + "\n" + "b" * 5, 30, width=12))
```

```text output
collected 996 items
test 000 ... ok
test 001 ... ok
[… 988 lines left out …]
test 990 ... ok
test 991 ... ok
test 992 ... ok
test 993 ... ok
test 994 ... ok
test 995 ... ok
test 996 ... FAILED
expected 3, got 4
1 failed
219
aaaaaaaaaaa…
bbbbb
```

### Rules

- The whole result, with the line in the middle, has at most `most` characters. One more line from the end would be too many.
- The kept lines and the line in the middle are joined with `\n`. A line break at the end of the text makes an empty last line, which is a line like any other.
- `most` is at least 60 and `width` at least 2. It can happen that no line is kept at the beginning, or none at the end.

### Hints

<details>
<summary>Hint 1: the number in the middle</summary>

The length of the middle line depends on how many lines are left out, and this on how many are kept. Build the whole result for a given number of lines at the end, and look whether it is short enough.

</details>

<details>
<summary>Hint 2: the beginning</summary>

Go through the lines and add up their lengths, each with one more for its line break. Stop before the sum gets larger than a quarter of `most`.

</details>

## Theory

### The two ends

In nearly everything that programs print, the ends are worth more than the middle. The beginning says what was started and with which settings. The end says how it went. An error is mostly near the end, and in Python the most important line is the very last one. So the end gets three quarters of the room.

### Say that something is missing

Without the line in the middle, the model takes what it sees for everything. It says "all 12 tests pass" when 984 are missing. With it, the model knows that it can ask for more, for example for lines 300 to 350 or for all lines that contain `FAILED`.

## Explanation

Whole lines are kept, since half a line of a log or a table is worth little and can mislead: `total: 1` was perhaps `total: 1,204`.

The width takes care of one bad case. A file without line breaks, such as a minified script, is a single line with a million characters. Without the second step, all of it would be left out.

Better than any cut is a tool that does not say so much: one that returns the failures only, or takes a word to look for. If the full text is kept in a file, the model can come back to it. Many agents do that: they write long results to a file and show the ends and the name.

## Afterwards

<details>
<summary>The output of a program is too long for a model. Which part should it see?</summary>

The beginning and, above all, the end, where the result and the errors stand. In between a line that says how much is missing.

</details>

<details>
<summary>Why must a shortened text say that it was shortened?</summary>

Otherwise the reader takes it for everything, and draws wrong conclusions from what is not there.

</details>
