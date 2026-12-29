---
name: pattern-undo
title: Taking back what was done, and doing it again (command)
tags: [design-patterns, data-structures]
difficulty: Intermediate
---

## Statement

Every editor can take back the last step, and the one before, and the first one from an hour ago. To keep a copy of the whole text for each step would fill the memory with large documents. It is enough to remember the *change*: at which place, what was there before, and what is there now. Whoever has these three things can go forward and backward.

The change becomes a thing of its own that one can store, collect and turn around. This is the idea of the pattern with the name command.

Write a class `Editor(text="")`. `editor.text` is the current text.

- `replace(start, end, new)` replaces the letters from `start` up to but not including `end` with `new`. With `start == end`, it only inserts, and with `new = ""`, it only deletes. It raises a `ValueError` unless `0 <= start <= end <= len(text)`.
- `undo()` takes back the last step, `redo()` does the step again that was taken back last. Both return whether there was one.
- `with editor.together():` makes a single step of all changes in the block. If the block ends with an exception, everything is as it was before the block, and the exception goes on.

Nobody wants to take back single letters. So an insertion belongs to the same step as the insertion right before it if it begins exactly where that one ended, and if that one did not end with a space. In this way, one word becomes one step.

### Example

```python
editor = Editor("The cat sat.")
editor.replace(4, 7, "dog")
for i, letter in enumerate(" down here"):
    editor.replace(11 + i, 11 + i, letter)
with editor.together():
    editor.replace(0, 3, "A")
    editor.replace(len(editor.text), len(editor.text), "..")
print(editor.text)
while editor.undo():
    print(editor.text)
editor.redo()
print(editor.text)
```

```text output
A dog sat down here...
The dog sat down here.
The dog sat down .
The dog sat .
The dog sat.
The cat sat.
The dog sat.
```

Thirteen changes have become five steps.

### Rules

- After a new change, there is nothing to redo anymore.
- A change that replaces something with the same text is no step and has no effect at all.
- An insertion is a change with `start == end`. It is not added to the step before if there was an `undo`, a `redo` or a block in between.
- A block within a block belongs to the outer one. `undo` and `redo` are not called within a block. An empty block is no step.
- If a block fails, the steps that could be redone before can still be redone.
- Only the changes are stored, and not the text for each step. The tests make 400 changes in a text of a million letters.

### Hints

<details>
<summary>Hint 1: going backward is a change as well</summary>

A change is a triple `(start, old, new)`. The opposite change is `(start, new, old)`. So a single function that applies a change is enough for both directions.

</details>

<details>
<summary>Hint 2: always a list</summary>

If each step is a list of changes, a block is no special case. In which order do they have to be taken back?

</details>

<details>
<summary>Hint 3: when does a new word begin?</summary>

It is not enough to compare the places. After an `undo`, the next letter may accidentally begin where an old step ended. Remember if the last step is still open.

</details>

## Explanation

The positions in a change are only valid in the text in which it was made. "At place 11" means something else after three letters were deleted at the front. That is why one can only take back in exactly the opposite order, and why a block has to be undone from its end. If two people work on the same text, this no longer holds. Then the places have to be converted, or each letter gets a name of its own. The editors in which many people write at once do this.

There are two ways to undo something: to store the opposite change, or to store the state before. The second one is simpler and always right, but needs memory. The first one works only if each change can be turned around. "Delete all" can be turned around if one keeps what was deleted. "Send a mail" cannot. In that case the best one can do is a [new action that makes up for it](dtx-saga).

It is worthwhile to look at which operations the class offers. `replace` is the only one. Inserting and deleting are special cases of it. If each button had an undo of its own, there would be thirty places for errors, and in a year somebody would forget one.

That a failed block leaves no trace is the same promise that a [transaction](dbwal-aries-undo) gives. A database keeps the same list for this, with the values before and after each change. It uses it in both directions, too: forward after a crash for what was finished, backward for what was not.

## Afterwards

<details>
<summary>What does a program have to remember about a change so that it can be undone and done again?</summary>

The place, what was there before, and what is there afterward.

</details>

<details>
<summary>Why do the changes of a step have to be undone from the last to the first?</summary>

Each position refers to the text at the time of the change. Only in the opposite order is the text the same as then.

</details>

<details>
<summary>Why does the list for redoing get lost with a new change?</summary>

The steps in it belong to a text that no longer exists. Their places would point to the wrong letters.

</details>
