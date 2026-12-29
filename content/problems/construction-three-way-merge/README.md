---
name: construction-three-way-merge
title: Two people change the same file (three-way merge)
tags: [software construction, version control]
difficulty: Advanced
---

## Statement

You and somebody else have both changed the same file. In your version a line is there that is missing in theirs. Have you added it, or have they removed it? From the two versions alone nobody can tell. One needs a third one: the *base*, from which both have started. If the line is in the base, they have removed it. If it is not, you have added it. This is how git puts two changes together.

A text is a list of lines. Write two functions.

`merge(base, ours, theirs)` returns the merged text:

1. A line of the base is *fixed* if it is still there in both versions. `matches(a, b)` is given and says which lines of `a` are still there in `b`, and where.
2. The fixed lines cut each of the three texts into pieces: what stands before the first fixed line, between each two of them, and behind the last one. Pieces can be empty.
3. The result has all fixed lines, and between them one piece for each three that belong together. If only one side has changed its piece, take that one. If both have made the same of it, take it once. If both have changed it and differ, there is a conflict: put the pair `(piece of ours, piece of theirs)`, a tuple of two lists, in place of the lines.

`revert(now, before, after)` takes back an old change. Some time ago, a change has made `after` out of `before`. Since then other changes have followed, and the text is `now`. Return the text of today without that one change, with conflicts as above. You need nothing new for it: it is a merge, if you choose the right base.

### Example

```python
base = ["milk", "bread", "eggs", "salt", "rice"]
ours = ["milk", "rye bread", "eggs", "salt", "rice", "tea"]
theirs = ["bread", "eggs", "salt", "brown rice"]
for line in merge(base, ours, theirs):
    print(line)

print(revert(["a", "b", "new", "c", "D"], ["a", "b", "c"], ["a", "b", "new", "c"]))
```

```text output
(['milk', 'rye bread'], ['bread'])
eggs
salt
(['rice', 'tea'], ['brown rice'])
['a', 'b', 'c', 'D']
```

At the top, one side has changed the bread and the other has removed the milk above it. No fixed line stands between them, so that is a conflict. At the end it is the same with the rice and the tea.

### Rules

- Use `matches(base, ours)` and `matches(base, theirs)` to find the fixed lines. Sometimes there are several ways to match two texts, and this makes clear which one is meant.
- A conflict contains the whole pieces of both sides, also those lines in them that only one side has changed.
- A piece that is empty on all three sides leaves nothing in the result. A conflict may have an empty list on one side.
- The three texts are not changed, and the result is a new list.

### Hints

<details>
<summary>Hint 1: walk along the fixed lines</summary>

For each fixed line, you know its place in all three texts. Keep three counters that say how far you have come in each. The piece before the next fixed line is what lies between the counter and its place.

</details>

<details>
<summary>Hint 2: the last piece</summary>

Behind the last fixed line there is one more piece. What if you pretend that there is a fixed line right behind the end of all three texts?

</details>

<details>
<summary>Hint 3: taking back a change</summary>

Start from `after`. Two things have been made of it: the text of today, and, if one goes back, `before`. Both changes should be in the result.

</details>

## Theory

### What the base is worth

With two texts, there is one question for each difference: which side is right? With the base, the question answers itself in most cases: the side that has *done* something. Only where both have done something has a person to decide.

So the result depends on the choice of the base, and everything that git does with changes is a merge with a suitable one:

| what one wants | base | one side | other side |
| --- | --- | --- | --- |
| join two branches | last common version | ours | theirs |
| take over one change from elsewhere (cherry-pick) | the version before it | now | the version after it |
| take back one change (revert) | the version after it | now | the version before it |

### No conflict does not mean no problem

The merge looks at lines and knows nothing about what they mean. You rename a function, and somebody else adds a call to it with the old name, far away in the file. Both changes are taken, there is no conflict, and the program is broken. So the tests have to run again *after* a merge, even if both versions passed them.

## Explanation

The additional fixed line at the end saves a second copy of the code for the last piece. Forgetting this piece is the most frequent mistake, and it loses lines without a word.

Neighboring lines are in conflict even if each side has changed another one of them, as with the milk and the bread. The rule needs a line between two changes that both sides have kept. git is as strict as that, and for a good reason: two changes that touch each other often belong to the same thought.

The matching is the longest common subsequence of the two texts, by a table with one entry for every pair of lines. git uses the method of Eugene Myers, which is fast when the texts are similar. If a file has many equal lines, such as closing brackets, the longest match is not always the one that a person would choose. Then the pieces look strange, and conflicts appear where nobody expects them.

The method with fixed lines is called *diff3*, after an old Unix program that does it. git shows a conflict with `<<<<<<<`, `=======` and `>>>>>>>`. With the setting `merge.conflictStyle diff3`, it shows the piece of the base as well, and with that one can see what each side has done.

## Afterwards

<details>
<summary>Why does a merge need a third version besides the two?</summary>

If a line stands in only one of the two, it was either added there or removed in the other. The common base tells which.

</details>

<details>
<summary>How can taking back an old change be done with a merge?</summary>

The version after the change is the base. One side is the text of today, the other side is the version before the change.

</details>

<details>
<summary>A merge went through without a conflict. Why do the tests have to run again?</summary>

It compares lines and not meanings. Two changes at different places can contradict each other, such as a new name for a function and a new call with the old one.

</details>
