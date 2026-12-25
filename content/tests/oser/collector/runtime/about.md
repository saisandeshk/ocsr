The tests run your program as `./runtime full <slots>` or `./runtime always <slots>`. With `full` it collects only when no slot is free for a new pair, with `always` before every new pair. The instructions come on standard input, one per line:

| Instruction | Effect |
| --- | --- |
| `PUSH 5`, `NIL` | Push a number or nil |
| `PAIR` | Replace the top two values with a new pair of them |
| `FIRST`, `SECOND` | Replace the pair on top with one of its values |
| `DROP` | Remove the top value |
| `BIND` | Move the top value to the bindings |
| `GET 0` | Push a copy of a binding. 0 is the newest one |
| `UNBIND` | Remove the newest binding |
| `COLLECT` | Collect now and print how many pairs are live |

At the end the program prints the stack, bottom first, then the most slots that were in use at once, and the number of collections, those of `COLLECT` included:

```console
$ printf 'PUSH 1\nNIL\nPAIR\nCOLLECT\nPUSH 7\n' | ./runtime full 4
live 1
(1,nil)
7
peak 1
collections 1
```

- An instruction that cannot be done ends the run. The program then prints `error at 3`, counting instructions from 0, and nothing after it. It returns 1.
- 64 slots, 64 values and 64 bindings are enough for all tests.

The files of the earlier steps become part of the program by themselves.
