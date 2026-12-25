The tests call this function:

```c
/* What the first bytes of the four pages are, as text. */
struct views {
    char child[5], parent[5];
};

/* Runs the experiment once with a new anonymous mapping. The pages begin
   with a, b, c and d. The child writes A to page 0 and C to page 2.
   Afterwards both look at all four. False when the system refuses
   a mapping, a pipe or a child. */
bool observe(bool shared, struct views *v);
```

When `observe` returns, whatever it says, the child has ended and is collected, and no pipe is open that was not open before.

They also run your program as `./cow private` and `./cow shared`:

```console
$ ./cow private
child AbCd
parent abcd
```

What you read in `maps` and `smaps`, the count of faults and the heap allocation are for you. Print them to standard error if you want them in the same program.
