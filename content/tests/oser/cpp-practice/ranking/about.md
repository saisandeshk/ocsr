The tests use this struct and call these two functions:

```cpp
struct record {
    std::string name;
    int score;
};

/* Whether a stands before b: the higher score, then the smaller name. */
bool before(const record &a, const record &b);

/* The best three in order, or all of them when there are fewer. */
std::vector<record> top_three(std::vector<record> records);
```

Two records that are identical both count: neither stands before the other, and both can be among the best three.

They also run your program. It reads a name and a score per line and prints the best three the same way:

```console
$ printf 'Cleo 5\nBen 8\nAna 8\nDan 1\n' | ./ranking
Ana 8
Ben 8
Cleo 5
```
