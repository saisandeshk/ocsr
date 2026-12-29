---
name: dbstore-log-index
title: Find it with one read, and throw away what is old (an index over a log)
tags: [databases, storage, indexes]
difficulty: Intermediate
---

## Statement

A file to which every change is added is quick to write and slow to read: the newest value of a key can stand anywhere, so one has to go through all of it. And it only grows, even if there are never more than ten keys. Two ideas make a real database of it. A dictionary in memory says where in the file the newest record of each key begins, so one read is enough. And from time to time, the records that still count are copied into a new file, and the old one is deleted. That is called *compaction*.

A `Disk` is given. It is a file that counts how much is read: `disk.append(data)` adds bytes at the end and returns the place where they begin, `disk.read(at, length)` returns bytes, and `disk.size()` is the length of the file. `disk.reads` and `disk.bytes_read` are the counters.

Each record is a line of text: the length of the rest in 6 digits, and then the JSON text of `[key, value]`. `pack(key, value)` makes the bytes of such a record. The value `None` says that the key was deleted.

Write the class `Store`:

- `Store(disk)` opens a file and builds the index. It goes through the file once.
- `set(key, value)` and `delete(key)` add a record.
- `get(key)` returns the value, or `None`. It reads the disk exactly once if the key has a value, and not at all otherwise.
- `compact(disk)` copies into the empty `disk` one record for each key that has a value, and nothing else. It returns a new `Store` on it.

### Example

A thousand sensors report a hundred times each.

```python
disk = Disk()
store = Store(disk)
for turn in range(100):
    for i in range(1000):
        store.set(f"sensor:{i}", turn * 1000 + i)
disk.reads = disk.bytes_read = 0
print(store.get("sensor:7"), disk.reads, disk.bytes_read)

small = store.compact(Disk())
print(disk.size(), small.disk.size(), small.get("sensor:7"))
```

```text output
99007 1 25
2677890 26890 99007
```

One read of a few bytes answers the question, in a file of nearly three megabytes. After the copy, a hundredth of it is left.

### Rules

- The index holds places in the file, and not values: values can be large. `store.disk` is the disk that was passed in.
- `get` reads the record that it needs, and no more: the head and the body together in one read.
- `delete` adds a record only if the key has a value. `set` always adds one.
- `compact` writes the records in the order in which their newest versions stand in the old file. No record of a deleted key is copied. The old file and the old store stay as they were.
- The file has no damaged records.

### Hints

<details>
<summary>Hint 1: what does the index need for one read?</summary>

To read the head first and the rest afterwards takes two reads. What else do you know at the moment when you write a record, or when you go through the file, that you could keep next to its place?

</details>

<details>
<summary>Hint 2: opening a file</summary>

Read it as a whole, once. Then walk along: 6 digits, the body, the next record. What do you do with the index when the value is `None`?

</details>

<details>
<summary>Hint 3: the order in the copy</summary>

The index knows the place of the newest record of each key. If you sort by it, you walk through the old file from the beginning to the end.

</details>

## Theory

### When may a sign for "deleted" go?

Compaction has read the whole file here, so a key that is not in the index has no older record anywhere, and the sign for its deletion can go as well. Large stores have many files and compact only some of them. Then the sign has to stay as long as an older file may contain a value of the key. If it goes too early, the old value comes back.

### What the copying costs

Suppose that a file is compacted whenever a share $s$ of its bytes still counts. To free $1 - s$ of it, one copies $s$. So for each byte of new data, about $s / (1 - s)$ bytes are written a second time. If one waits until a tenth still counts, this is 0.11, and the file is ten times as large as the data. At one half it is 1.0, with a file of twice the size. Space and work can be exchanged, and one cannot have both. The same trade comes back in every store that writes in this way.

## Explanation

The index is thrown away at every stop and built again from the file at the start. The file is the truth, and the index is only a faster way to it. So no crash can make the two disagree.

This is the design of Bitcask, the storage engine that was written for the database Riak. It has one limit: all *keys* have to fit into memory, while the values can fill the disk. To make a start fast, it writes beside each compacted file a small one that holds only the index.

Two questions cannot be answered well in this way. "All keys from `m` to `p`" needs a look at every key, since a dictionary has no order. And if there are more keys than memory, there is no index. Both lead to files whose records are sorted: [the LSM tree](dbstore-lsm-compaction).

A frequent mistake in `compact` is to go through the old file and copy every record whose key is in the index. That copies old versions, too. A record counts only if the index points at this very place.

## Afterwards

<details>
<summary>What does a hash index over a log hold, and what is its limit?</summary>

For each key, the place of its newest record in the file. All keys have to fit into memory, and it cannot answer questions about a range of keys.

</details>

<details>
<summary>What is compaction?</summary>

Copying the records that still count into a new file and deleting the old one. Older versions of a key and deleted keys stay behind.

</details>

<details>
<summary>Why is a deletion a record of its own, and when may this record go?</summary>

Nothing in the file is ever changed, so the deletion has to be added like any other change. It may go when no older file can contain a value of the key any more.

</details>
