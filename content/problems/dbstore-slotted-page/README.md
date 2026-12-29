---
name: dbstore-slotted-page
title: A row that moves and keeps its address (slotted page)
tags: [databases, storage]
difficulty: Advanced
---

## Statement

A database reads and writes blocks of a fixed size, its *pages*. Rows have different lengths, they are deleted, and they grow. If an index remembered at which byte a row begins, every move of a row would make the index wrong. So one puts a small table at the beginning of each page. It says where each row is. The outside world knows only the number in this table, the *slot*. A row can now move within its page, and nobody has to be told.

A page is a `bytearray`. All numbers in it take 2 bytes, the larger byte first:

- bytes 0 and 1: how many slots there are,
- then 4 bytes for each slot: the place where its row begins, and the length of the row. A slot whose row was deleted has the place 0 and the length 0,
- free space, and the rows at the end of the page. Between them there can be gaps.

Write the class `Page`:

- `Page(data)` works on an existing `bytearray`. One that is all zeros is an empty page. Everything has to be kept in these bytes and nothing beside them, because only they are written to the disk.
- `insert(row)` stores the bytes `row` and returns the number of its slot. It takes the free slot with the smallest number, and adds a slot only if none is free. If the page has no room, it returns `None` and changes nothing.
- `read(slot)` returns the row as `bytes`, or `None` if the slot was deleted.
- `delete(slot)` frees the slot and the bytes of its row.
- `update(slot, row)` puts another row, longer or shorter, into the same slot and returns `True`. If there is no room for it, it returns `False`, and the old row stays.

### Example

A page of 64 bytes. Row 1 is deleted, and a longer row comes. No gap is large enough for it, but all gaps together are.

```python
page = Page(bytearray(64))
print([page.insert(row) for row in (b"a" * 15, b"b" * 15, b"c" * 15)])
print(page.data[:14].hex(" ", 2))
page.delete(1)
print(page.insert(b"d" * 16), page.read(2))
print(page.data[:14].hex(" ", 2))
print(page.insert(b"e"), page.update(1, b"D"), page.insert(b"e" * 11))
```

```text output
[0, 1, 2]
0003 0031 000f 0022 000f 0013 000f
1 b'ccccccccccccccc'
0003 0031 000f 0021 0010 0012 000f
None True 3
```

Row 2 has moved from byte 0x13 to byte 0x12, and slot 2 still leads to it. At the end 4 bytes are free. A new slot would take them all, so there is no room for a row of one byte, until row 1 becomes shorter.

### Rules

- Free is whatever is taken neither by the count, nor by the slots, nor by a row that is there. If a row fits into the free bytes, `insert` and `update` must find room for it, wherever these bytes lie. A new slot needs 4 of them.
- A deleted slot at the end of the table stays there. The number of slots never becomes smaller.
- For `update`, the bytes of the old row count as free.
- Which bytes lie in the gaps and where exactly a row lies is up to you. Two rows never overlap.
- A row has at least one byte. `read`, `delete` and `update` are called with slots that exist, `update` only with one that has a row. To delete a slot twice changes nothing.
- A page has at most 65,535 bytes. `page.data` is the `bytearray` that was passed in, and it keeps its length.

### Hints

<details>
<summary>Hint 1: two questions before a row is stored</summary>

Is there enough room at all? And does it lie in one piece between the end of the table and the first row? If the answer to the first is yes and to the second no, what can you do?

</details>

<details>
<summary>Hint 2: pushing together</summary>

Take all rows that are there, put them against the end of the page, one next to the other, and write their new places into the table. Copy the rows out first, or you write over one that you still need.

</details>

<details>
<summary>Hint 3: one way for all changes</summary>

If you push together every time, one helper is enough: it gets the list of all rows, with `None` for an empty slot, and writes the whole page anew. It is slower than needed, and right. Then `insert`, `delete` and `update` only change the list.

</details>

## Theory

### Why the two parts grow toward each other

The table grows with the number of rows and the rows with their lengths. Nobody knows beforehand whether a page will hold ten long rows or two hundred short ones. If the table starts at one end and the rows at the other, all space between them is there for either, and no border has to be chosen.

### What an address costs

An index entry names a row by the number of its page and its slot. PostgreSQL takes 6 bytes for that, 4 for the page and 2 for the slot. To follow it costs one more look into the page that has been read anyway, and that is almost nothing compared with the reading.

If a row becomes too long for its page, it has to go to another one. Some databases then leave in its slot a note that says where it went. So even that does not change the index.

## Explanation

The solution writes the page anew at each change, from the list of its rows. For a page in memory with a hundred rows this takes microseconds. A real database pushes together only when the room is not in one piece, because a page is used by others at the same time.

A slot that is free may be given to another row, and that is dangerous: if an index still has an entry for the old row, it leads to a stranger. So the entries have to be removed *before* the slot is used again. In PostgreSQL this is the order in which `VACUUM` works: first the indexes, and then the slots.

For the same reason the slots behind a deleted one must not move up. Their numbers are written down elsewhere.

A frequent mistake is to forget the 4 bytes of a new slot: the row fits, the table grows into its last bytes, and one row on the page is broken. The error shows only on a page that is full to the last byte, so test that.

## Afterwards

<details>
<summary>What does an index remember about a row, and why not the byte at which it begins?</summary>

The number of the page and the number of the slot. The slot stays the same when the row moves within the page, and the byte does not.

</details>

<details>
<summary>Why does the table of slots stand at one end of the page and the rows at the other?</summary>

Both grow into the same free space. So it does not have to be known beforehand whether there will be many short rows or few long ones.

</details>

<details>
<summary>A row was deleted. What has to happen before another row gets its slot?</summary>

All index entries that point to the slot must be gone. Otherwise they would lead to the wrong row.

</details>
