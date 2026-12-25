The tests run your program. It reads lines from its standard input, each a plan in postfix order, and prints the same plan with parentheses around every pair:

```
list filter | count &&      ((list | filter) && count)
list                        list
```

- Words and operators are separated by blanks. The operators are `|` and `&&`, and every other word is the name of a command.
- For a line that is no complete plan the program prints `error` and nothing else, and goes on with the next line. That is an operator without two operands, or operands that nothing joins.
- A line without any words prints nothing.
- You choose how many words a line may have, but at least 100. A longer line is either done right or an `error`, never cut short.
- However many lines are wrong, the next good one works: nothing of them is kept.

The walk that gives the words back in postfix order is for you: the tests do not look at it.
