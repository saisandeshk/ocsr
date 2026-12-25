The tests start the program and read what it prints and which file it leaves:

```
$ ./journal-records append colors.log red blue
$ ./journal-records append colors.log ''
$ ./journal-records list colors.log
0 1 "red"
19 2 "blue"
39 3 ""
```

- `append` adds a record for each value and creates the file if there is none. The numbers begin with 1 and go on in the next run. It ends with status 0 only when all bytes are in the file.
- `list` prints a line for each record: the byte where it begins, its number, and the value between quotes, as it is.
- A record is a header of 16 bytes and the value, and nothing else is in the file. What the header has where is up to you, but it has a version, and the checksum protects the header too.
- When `list` comes to something that is not a whole and correct record, it stops there, prints a message to standard error and ends with status 1. It has printed the records before it.

Damaged means: any bit that was changed, two bytes that changed places, a record that was cut, or zeros where a record should be. A length that makes no sense is damage too, and does not bring the program down.

The version, the comparison with a fixed record, and the promise that you state are not tested.
