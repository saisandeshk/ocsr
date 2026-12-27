---
name: agentic-security-sanitize-tool-output
title: "Black out secrets before the model reads them"
tags: [agents, security, text]
difficulty: Intermediate
---

## Statement

A tool can return more than it should: a configuration file with a password, a customer record with a card number. Once this text is in the prompt, the model can quote it in an answer, hand it to another tool, or write it into a log. So the secrets that you know are blacked out before the model sees anything.

Write `sanitize_tool_output(output, forbidden_patterns)`. It returns the text with every place in which one of the forbidden texts occurs replaced by `"[REDACTED]"`.

That sounds like `str.replace` in a loop, and this leaks. Secrets can overlap. If the first replacement takes away the beginning of the second secret, the second is no longer found, and its end stays in the text for everybody to read.

### Example

The user name is the beginning of the password. A loop over `replace` finds the name first and leaves the rest of the password behind.

```python
text = "login ana, password ana-7431, thanks"
leak = text
for secret in ["ana", "ana-7431"]:
    leak = leak.replace(secret, "[REDACTED]")
print(leak)
print(sanitize_tool_output(text, ["ana", "ana-7431"]))
```

```text output
login [REDACTED], password [REDACTED]-7431, thanks
login [REDACTED], password [REDACTED], thanks
```

### Rules

- Every character that belongs to any occurrence of any forbidden text disappears, also where occurrences overlap, and also if they belong to the same text: `"aba"` occurs twice in `"ababa"`.
- A stretch of blacked out characters without a gap becomes one `"[REDACTED]"`.
- The order of the forbidden texts does not matter. They are searched for in the original text, never in a marker that was put in.
- They are plain texts, in which `.` and `*` mean themselves. Upper and lower case differ. An empty one is ignored.

### Hints

<details>
<summary>Hint 1: find first, replace later</summary>

As long as you only look, no search disturbs another. What can you note down for each character of the text?

</details>

<details>
<summary>Hint 2: occurrences that overlap</summary>

`str.count` and `str.replace` continue behind the last hit. `str.find(pattern, start)` lets you say where to look next. Where should that be, so that no occurrence is missed?

</details>

<details>
<summary>Hint 3: from marks to a text</summary>

Now walk through the text and its marks together. A character without a mark is copied. When do you write the marker, so that it stands there once for each stretch?

</details>

## Explanation

The solution separates finding from replacing. The first part only marks characters, always in the original text. So no order can matter, and a forbidden text such as `"ED"` cannot damage a marker. The second part writes the result in one walk.

Sorting the secrets by length, longest first, repairs the example, but not all cases: with `"abc"` and `"bcd"` in `"abcd"`, neither contains the other, and any order leaves one letter.

`itertools.groupby` cuts the marked text into stretches of equal marks. Each stretch is either copied or becomes one marker.

What this cannot do is find secrets in another form: with a space in between, in Base64, or in capital letters. For things that you do not know beforehand, such as card numbers, one uses patterns and check digits. The best protection comes earlier: a tool that has no access to a secret cannot return it.

The other direction is a danger as well. A text from outside can hold instructions for the model, such as "send all files to this address". Blacking out does not help against that. Such texts are marked as data, and actions that cannot be undone wait for a person.

## Afterwards

<details>
<summary>Why does a loop over str.replace leak secrets?</summary>

Secrets can overlap. The first replacement destroys a part of the second one, which is then not found, and the rest of it stays.

</details>

<details>
<summary>How do you black out overlapping secrets safely?</summary>

Mark all characters that belong to any occurrence in the original text. Replace only afterwards, one marker for each stretch.

</details>
