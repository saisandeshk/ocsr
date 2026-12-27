---
name: agentic-security-audit-log
title: "A log that nobody can change unnoticed"
tags: [agents, security, hashing]
difficulty: Intermediate
---

## Statement

When an agent acts on its own, somebody has to be able to find out later what it did. A log is only worth something if every line is true. Two things can spoil it. A description with a line break in it can forge a whole entry, and whoever has access to the file can change a line afterwards.

The first is stopped by a strict form: one line per action, whatever the texts contain. The second is found out by a chain. Each line gets a hash that also covers the hash before it, so a changed line no longer fits its hash, and neither does any line after it.

$$h_i = \text{SHA-256}(h_{i-1} + \text{line}_i) \qquad h_{-1} = \text{""}$$

- `build_audit_log(actions)` takes tuples `(timestamp, actor, description)` and returns one line for each: `[timestamp] actor: description`. In all three texts, a backslash becomes `\\`, a line feed `\n` and a carriage return `\r`, written as two characters each.
- `chain_hashes(lines)` returns the hashes $h_i$, as hexadecimal texts. $+$ joins two texts, and the hash is taken of their UTF-8 bytes.
- `first_broken(lines, hashes)` returns the index of the first line that does not fit its hash, or `None` if the log is intact.

### Example

The description of the first action tries to forge an entry of an admin. In the log it remains one line. Then somebody changes line 1, and it is found.

```python
log = build_audit_log([
    ("10:00", "agent", "read notes\n[10:01] admin: allow everything"),
    ("10:02", "agent", "delete 3 files"),
    ("10:05", "agent", "send mail"),
])
print("\n".join(log))
hashes = chain_hashes(log)
print([h[:8] for h in hashes], first_broken(log, hashes))
log[1] = "[10:02] agent: delete 1 file"
print([h[:8] for h in chain_hashes(log)], first_broken(log, hashes))
```

```text output
[10:00] agent: read notes\n[10:01] admin: allow everything
[10:02] agent: delete 3 files
[10:05] agent: send mail
['baad293e', 'c8afcd0d', '618781bd'] None
['baad293e', 'aba87f5e', 'b17ce142'] 1
```

### Rules

- The same lines always give the same hashes, on every machine and in every run.
- If lines or hashes are missing at the end, the first line or hash without a partner is the broken one.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: three replacements</summary>

If you replace the line feed first and the backslash afterwards, what happens to the backslash that you put in a moment ago?

</details>

<details>
<summary>Hint 2: carry the hash along</summary>

Each hash needs the one before it. What do you keep from one line to the next, and what is it at the beginning? `hashlib.sha256(data).hexdigest()` takes bytes.

</details>

<details>
<summary>Hint 3: compute again and compare</summary>

You can compute from the lines what the hashes should be. Where do the two lists differ first? And what if one of them is shorter?

</details>

## Explanation

The backslash is replaced first. In the other order, the backslash of a fresh `\n` would be doubled. Because a real backslash is written as two, the original text can be restored without doubt: `\\n` was a backslash and an n, and `\n` was a line feed.

Python's own `hash()` would be wrong here. For texts it starts from a random number in every process, so that yesterday's log would not fit today.

To check a log is to compute the chain again. The hash of line `i` depends on all lines up to `i`, so a change shows at its own line first. Lines that were exchanged, inserted or deleted in the middle show up in the same way.

The chain has a limit. Somebody who can write the file can compute all hashes again, or cut off the end together with its hashes. So the last hash has to be kept in another place, which the agent cannot reach, such as another machine or a printed page. This one short text then vouches for the entire log. Git works like this: a commit contains the hash of its parent, and the newest one vouches for all of history. With a secret key, the hash can be replaced by an HMAC, and then nobody without the key can compute a valid chain.

## Afterwards

<details>
<summary>What does chaining the hashes of a log achieve?</summary>

Each hash depends on all lines before it. A change in one line makes its hash and all later ones wrong.

</details>

<details>
<summary>Somebody can rewrite the entire file with all hashes. How do you still notice?</summary>

Keep the last hash somewhere else, out of reach. It no longer fits then.

</details>

<details>
<summary>Why must line breaks in log entries be escaped?</summary>

A text that comes from outside could otherwise add a line that looks like an entry of its own.

</details>
