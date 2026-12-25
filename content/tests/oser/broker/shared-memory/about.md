Both programs are in your one file, and the first argument says which it is. The second is the name of the shared memory object.

```console
$ ./shared-memory write /revision 3 ready
$ ./shared-memory read /revision
revision 3, status ready
```

`write`
- stores the revision, from 0 to 4,294,967,295, and the status, which has 1 to 31 bytes, and ends with status 0,
- takes the place of a record that is there already,
- refuses a longer status with a message on standard error and status 1. Then nothing is stored.

`read`
- prints the record on one line, removes the name and ends with status 0,
- ends with status 1 and a message on standard error when there is no such object, or when it is too small for a record.

Other programs can see the object under its name in `/dev/shm`, and so do the tests. How the record is laid out in it is up to you.

The comparison of the two addresses is for you.
