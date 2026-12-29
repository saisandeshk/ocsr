---
name: web-signed-session
title: A ticket that the guest carries and cannot change (signed cookies)
tags: [web, security, sessions]
difficulty: Intermediate
---

## Statement

After the login, a server has to recognize its guest at each request. It can keep a list of all guests, or it can write everything on a ticket and let the guest carry it: "this is user 7, until ten o'clock". The second way needs no list, but the ticket lies in the hands of the guest. Everything in it may have been changed. So the server signs it, with a key that only the server has.

- `issue(data, keys, now, lifetime)` returns the ticket for a dictionary, as a string.
- `read(ticket, keys, now)` returns the dictionary again, or `None` if the ticket is not to be believed.

`keys` is a list of `bytes`, the newest key first. Signatures are made with the first one, and those of all of them are accepted. So a key can be replaced without sending all guests back to the login. `now` and `lifetime` are whole numbers of seconds.

A ticket consists of two parts with a dot between them:

- The **body** is the text `json.dumps({"data": data, "until": now + lifetime})`, as UTF-8, in base64.
- The **signature** is the HMAC of the body with SHA-256, in base64. It is made from the characters of the body as they stand in the ticket: `hmac.new(key, body.encode(), hashlib.sha256).digest()`.

For base64, `b64(raw)` is given. It uses only letters that can stand in a cookie, and leaves out the `=` at the end. `unb64(text)` turns it back.

### Example

A ticket is signed with last year's key, and read with both keys. Then somebody changes the 7 in it to a 1.

```python
old, new = b"last year's key", b"this year's key"
ticket = issue({"user": 7}, [old], now=1000, lifetime=60)
print(ticket.replace(".", "\n."))
print(read(ticket, [new, old], now=1059), read(ticket, [new, old], now=1060))
print(read(ticket, [new], now=1059))
body, signature = ticket.split(".")
forged = b64(unb64(body).replace(b"7", b"1"))
print(unb64(forged), read(forged + "." + signature, [old], now=1000))
```

```text output
eyJkYXRhIjogeyJ1c2VyIjogN30sICJ1bnRpbCI6IDEwNjB9
.cOUzoVbdJvExihvUzFZztWcFsHrEako5jwgoGMd8nxk
{'user': 7} None
None
b'{"data": {"user": 1}, "until": 1060}' None
```

Anybody can read the ticket, and anybody can write another one. What they cannot do is sign it.

### Rules

- A ticket is good as long as `now < until`.
- `read` returns `None` for every string that is not a good ticket. Whatever the guest sends, nothing is raised: an empty string, no dot, several dots, letters that do not belong to base64, letters that are not ASCII.
- Only the exact string that `issue` made is good. The same ticket with something added, in the signature too, is not.
- Nothing from the body is used before the signature has been found right.
- `data` holds only what JSON can hold, and comes back equal.
- Signatures are compared with `hmac.compare_digest`, not with `==`.

### Hints

<details>
<summary>Hint 1: which way round to compare</summary>

There are two ways to check a signature. One can turn the text from the guest into bytes and compare those, or make the right signature as text and compare the texts. In which of the two can the guest's text raise an error, or be read as something that it is not?

</details>

<details>
<summary>Hint 2: what the comparison accepts</summary>

`hmac.compare_digest` takes two strings only if both are pure ASCII. With two `bytes`, it takes everything.

</details>

<details>
<summary>Hint 3: cutting it in two</summary>

`ticket.partition(".")` always gives three parts, also when there is no dot. What does the signature look like if there are two dots, and does it still need a check of its own?

</details>

## Theory

### Why a plain hash is not enough

With `sha256(body)` in place of the signature, the guest could change the body and compute the hash again. Everybody can do that. The HMAC mixes a secret into the hash, so only somebody who has the key can make the right value for a new body. All other values are guesses, and there are $2^{256}$.

It also matters *how* the secret is mixed in. `sha256(key + body)` looks good and is not: whoever knows this value for one body can go on computing from it, and gets the right value for a longer body without the key. The HMAC hashes twice, and that way is closed:

$$\text{HMAC}(k, m) = H\big((k \oplus \text{opad}) \,\|\, H((k \oplus \text{ipad}) \,\|\, m)\big)$$

Here $\|$ puts two texts one behind the other, and ipad and opad are two fixed patterns that make two different keys out of one.

## Explanation

The order in `read` is the point: first the signature, then the content. Before the signature has been checked, the body is a text from a stranger, and a reader for JSON is a large program to give it to.

The solution makes the right signature as text and compares it with the text of the guest. The other way has a trap. Python's base64 reader skips letters that it does not know. So a signature with a `!` in the middle would be turned into the right bytes, and there would be many good versions of each ticket. A list of tickets that were taken back would then miss all but one.

`==` stops at the first letter that differs, so the time that it takes says something about how many were right. [A comparison that takes the same time](hwsec-constant-time) is a problem of its own.

The well-known form of such a ticket is the *JSON Web Token*, with a third part in front that names the method of the signature. Early libraries believed that part, and it could say `none`. The lesson is the same as here: the method belongs to the server, and the ticket has no say in it.

A signed ticket cannot be taken back before its time is over. The server keeps no list, so there is nothing to strike it from. Hence the short lifetimes, or a list after all, of the few that were taken back. And a signature hides nothing. What the guest should not see does not belong in the ticket.

## Afterwards

<details>
<summary>What does a signed cookie protect against, and what not?</summary>

Against changes. It can still be read by whoever has it, and used by a thief until its time is over.

</details>

<details>
<summary>Why does the server need a key, and not only a hash?</summary>

Everybody can compute a hash for a changed text. Only somebody with the key can compute the right HMAC.

</details>

<details>
<summary>How do you replace the key without logging everybody out?</summary>

Sign with the new one, and accept both until the last ticket with an old signature has run out.

</details>
