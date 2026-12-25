The tests start your program with a file for its state and the value to begin with, as in `./deduplication state 10`. Each line of its input is a request: a client, the number of the request, and what to add. It answers each one with a line of its own, right away: the value after it.

```console
$ printf 'ana 7 3\nana 7 3\nana 8 1\n' | ./deduplication state 10
13
13
14
```

- The last request of a client may come again, also after a restart. It gets the same answer as before, and nothing is added.
- A number that this client has used for another amount, or one that is smaller than its last one, is answered with `refused` and changes nothing.
- Every client counts its requests for itself. A client is a word, a number is not negative, and an amount can be.
- The value to begin with only counts when the file is not there yet. What the file looks like is up to you, and you can make others beside it.
- The tests end your program with `SIGKILL`, at any moment. Once an answer is written, it still holds after a restart. A request that was not answered was carried out once or not at all.

They cannot switch the power off. Whether the state is really on the disk by then is for you to think through.
