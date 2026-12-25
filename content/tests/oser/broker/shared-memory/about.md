The writer and the reader are one program, started twice:

```
$ ./record write /weather 3 ready
$ ./record read /weather
revision 3, status ready
$ ./record remove /weather
```

- `write NAME REVISION STATUS` creates the shared memory object if there is none with this name, and stores the record. A record that is already there is replaced.
- `REVISION` is a whole number from 1 to 1,000,000,000. `STATUS` has 1 to 31 bytes, among them perhaps spaces. With anything else the program ends with status 1 and changes nothing.
- `read NAME` prints the record. It needs the right to read the object, not the right to write to it.
- `read` ends with status 1 and prints nothing on standard output when there is no object with this name, or no record in it: the object may be empty, or shorter than any record, or full of zero bytes or of `0xff` bytes.
- `remove NAME` removes the name. When there is none, it ends with status 1.
- The layout of the record is yours.

Print the address of the mapping on standard error. The tests do not look at it: comparing the addresses is up to you.
