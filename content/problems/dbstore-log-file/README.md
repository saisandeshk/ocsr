---
name: dbstore-log-file
title: A store that survives a crash after any byte (append-only log)
tags: [databases, storage, recovery]
difficulty: Intermediate
---

## Statement

A program keeps its data in a file. To change one value it writes the file anew, and in the middle of that the power goes. The old data are gone, and the new ones are not there yet. The way out is not to change anything that has been written: each change is a new *record* at the end of the file, and the last word on a key counts. A crash can then damage only the record that was being written, and all one has to do is to notice it.

A file is a `bytearray` here, and it only ever grows at its end, except when a damaged end is cut off. A record consists of

- 4 bytes: the length of the body, as a whole number, the largest byte first,
- 4 bytes: a checksum of those four bytes and the body, `zlib.crc32(length_bytes + body)`, in the same way,
- the body. It is the JSON text of `[key, value]`, as UTF-8. The value `None` says that the key was deleted.

Write two functions and a class.

- `record(body)` returns the bytes of a record with this body.
- `read_log(file)` reads records from the beginning and stops at the first one that is not complete or whose checksum is wrong. It returns a pair: the list of the bodies, and the number of bytes that they take with their heads.
- `Store(file)` opens a file. `get(key)` returns the value, or `None` if there is none, `set(key, value)` changes it, and `delete(key)` removes it. Whatever is in the file after a crash, opening it gives all changes that were complete.

### Example

A price is changed from 20 to 25, and the power fails after each possible number of bytes. What does the store say after the restart?

```python
file = bytearray()
Store(file).set("price", 20)
before = len(file)
Store(file).set("price", 25)
seen = {}
for cut in range(before, len(file) + 1):
    price = Store(file[:cut]).get("price")
    seen[price] = seen.get(price, 0) + 1
print(before, len(file), seen)
print(bytes(file[:before]))
```

```text output
21 42 {20: 21, 25: 1}
b'\x00\x00\x00\r\x1c\xfc[\xa2["price", 20]'
```

Of the 22 places where the write can stop, 21 leave the old price and only the last one gives the new one. No other answer is possible.

### Rules

- The body is made with `json.dumps([key, value]).encode()`. Keys are texts, values are numbers or texts.
- `record(body)` works for any bytes, also for none. `read_log` does not look at what a body means.
- `Store(file)` changes the very `bytearray` that is passed in. Two stores are never open on the same file at the same time.
- When a file is opened, everything behind the last good record is cut off. A file that ends with a good record is left as it is.
- `set` always writes a record, also if the value is the same as before. `delete` writes one only if the key has a value.
- `get` must not read the file.

### Hints

<details>
<summary>Hint 1: is there enough left?</summary>

There are two ways in which a record can be incomplete. Not even the 8 bytes of its head may be there, or the head is there and promises more bytes than follow. `file[a:b]` gives fewer bytes than asked for without an error, so the length has to be compared.

</details>

<details>
<summary>Hint 2: why the end must be cut off</summary>

Suppose the damaged end stays, and the next `set` puts its record behind it. What does `read_log` find when the file is opened the next time?

</details>

<details>
<summary>Hint 3: numbers and bytes</summary>

`struct.pack(">II", a, b)` turns two numbers into 8 bytes, and `struct.unpack(">II", eight)` does the reverse. `n.to_bytes(4, "big")` and `int.from_bytes(four, "big")` do the same for one number.

</details>

## Theory

### What the length and the checksum are for

The length says where the next record begins. Without it, one would need a sign for the end, such as a new line, and no body could contain that sign.

If a write only ever stopped early, the length would be enough to see it. But a disk does not write byte by byte. It writes sectors, and after a power failure the second one may be on the disk and the first one not. Then the length is right and the bytes in between are old or zero. The checksum notices that. A random body passes the test with a chance of 1 in $2^{32}$, about one in four thousand million.

Some file systems leave zeros at the end of a file after a crash. Eight of them say: length 0, checksum 0. The CRC of no bytes at all *is* 0. If the checksum were only that of the body, a run of zeros would be a row of perfect empty records. That is why the length is included: the CRC of four zero bytes is not 0.

## Explanation

Everything depends on the order. A change counts only when its record is complete in the file, so `set` writes first and changes the dictionary afterwards. There is one moment that decides, and it is the last byte.

The most frequent mistake is to read the good part and leave the bad end where it is. The store then works, until the next start: the new records lie behind the damage, and `read_log` never gets there. Everything since the last crash is lost.

The rule "stop at the first bad record" is right for the end of the file. In the middle it is not harmless: one damaged byte in an old record throws away all that came after it. Real programs look whether good records follow. If so, this was no crash but a broken disk, and they refuse to start, so that somebody can fetch a copy.

One thing is missing here. When `write` returns, the bytes are usually in the memory of the operating system and not on the disk. Only after `fsync` may a program say "saved". Redis keeps its data in this way if one turns on its append-only file, and lets you choose how often to call `fsync`: after each change, once a second, or never.

The file grows forever, and each start reads all of it. [An index and a clean copy](dbstore-log-index) deal with that.

## Afterwards

<details>
<summary>Why is adding to the end of a file safer than changing it in place?</summary>

A crash can damage only what is being written. All older records are complete and are not touched any more, so the worst case is one unfinished record at the end.

</details>

<details>
<summary>What does each of the two numbers in the head of a record catch?</summary>

The length shows that a write stopped early, and where the next record begins. The checksum shows that the right number of bytes is there but not the right bytes.

</details>

<details>
<summary>What goes wrong if the damaged end is not cut off after a crash?</summary>

New records are written behind it. At the next start, reading stops at the damage, and all of them are lost.

</details>
