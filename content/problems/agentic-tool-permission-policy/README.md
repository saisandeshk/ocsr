---
name: agentic-tool-permission-policy
title: May it run that? (allow, ask, deny)
tags: [agents, tools, security]
difficulty: Intermediate
---

## Statement

An agent works in your terminal. If it has to ask for each `git status`, you say yes a hundred times a day, and soon without looking. If it never asks, it will one day delete something that you needed. So there are rules: some commands run at once, some only after a question, and some never.

`rules` is a list of pairs `(answer, pattern)`, where the answer is `"allow"`, `"ask"` or `"deny"`. A pattern is compared with a command word by word. A `*` as the last word of a pattern stands for any number of further words, also for none.

Write `decide(command, rules)`, which returns one of the three answers:

1. A shell can run several commands from one line. The line is cut wherever one or more of the characters `;`, `&`, `|` and the line break stand. Each part is looked at by itself, and parts without a word do not count.
2. If several rules match a part, the strictest answer counts: `"deny"` before `"ask"` before `"allow"`. If none matches, the answer is `"ask"`.
3. In a part with `$(`, `<(`, a backtick or `>`, something else happens as well: another command runs, or a file is written. Such a part gets `"ask"` where it would have got `"allow"`.
4. The strictest answer of all parts is the answer for the line. A line without any part gets `"ask"`.

### Example

```python
rules = [("allow", "git status"), ("allow", "git diff *"), ("allow", "grep *"),
         ("allow", "echo *"), ("ask", "git push *"),
         ("deny", "git push --force *"), ("deny", "rm -rf *")]
for line in ("git diff", "git diff main | grep TODO", "git difftool main",
             "git status --short", "git diff && rm -rf build", "rm -r -f build",
             "echo $(rm -rf build)", "git push --force origin"):
    print(f"{decide(line, rules):6}", line)
```

```text output
allow  git diff
allow  git diff main | grep TODO
ask    git difftool main
ask    git status --short
deny   git diff && rm -rf build
ask    rm -r -f build
ask    echo $(rm -rf build)
deny   git push --force origin
```

### Rules

- Words are what `split()` gives. They are compared exactly, with capitals and quotation marks.
- A pattern without `*` at the end matches only the command with exactly these words.
- Quotation marks are not looked at when the line is cut: `echo "a; b"` has two parts.

### Hints

<details>
<summary>Hint 1: the order of the answers</summary>

With a list `["allow", "ask", "deny"]`, the strictest of several answers is the `max` with `index` as its key.

</details>

<details>
<summary>Hint 2: cutting the line</summary>

`re.split(r"[;&|\n]+", line)` cuts at `&&`, `||` and the single characters alike.

</details>

## Theory

### Why each part counts

If one compares only the beginning of the line, `git diff && rm -rf build` is a `git diff`. This is the first thing that anyone tries who wants to get past such a rule, and a model writes such lines without any bad intention.

### Word by word

`git diff*` as a plain pattern for texts would also match `git difftool`, and that starts another program. `npm run test*` would match `npm run test-and-deploy`. If whole words are compared, this cannot happen.

### A list of forbidden things protects little

In the example, `rm -rf build` is denied, and `rm -r -f build` is not. Neither would be `rm -fr`, `/bin/rm -rf`, `find build -delete` or a line of Python that does the same. There are endless ways to say it. The protection lies in the second step: whatever nobody has allowed is asked about. A list of allowed things is a list of what somebody has looked at.

## Explanation

Even the allowed ones deserve a second look. `git diff --output=notes.txt` writes a file, and `git diff *` allows it. Whoever allows a program allows all its options. `find` has `-exec`, and an editor can start a shell.

Because of the quotation marks, a harmless `echo "a; b"` is asked about. That is the better side to be wrong on. A program that wants to be exact has to read the line as the shell does.

For the same reasons, rules are only half of it. The other half is a place in which little can go wrong: a container without access to the network, a copy of the folder, a user with few rights. Then the rules decide how often you are asked, and no longer what can happen to you.

## Afterwards

<details>
<summary>A rule allows "git diff *". Why is it not enough to compare the beginning of the line?</summary>

After `&&`, `;` or `|` comes another command, which the rule has never seen. Each part of the line has to be allowed by itself.

</details>

<details>
<summary>Why is a list of forbidden commands a weak protection?</summary>

The same thing can be said in endless ways. What is not known should be asked about, and only what somebody has looked at is allowed.

</details>
