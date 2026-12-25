The tests start the program in three ways. The words of the machine program always come on standard input.

```
$ echo '1007 4003 3403 2500 5410 4409 f000' | ./compare
7 10
$ echo '1007 4003 3403 2500 5410 4409 f000' | ./compare report 100
halt
retired 7
cycles 10
stalls 1
discarded 0
$ echo '1003 2000 f000' | ./compare without-forwarding 100
differs at 1: 2000 r0=0000 instead of r0=0006
```

- Without arguments it prints the number of retired instructions and of cycles, as the exercise says.
- `report` prints how the program ended (`halt`, `fault` or `limit`) and the counts. The number behind it is the limit: after so many retired instructions the program ends in the cycle of the last one. `discarded` counts the fetches that a taken jump threw away.
- `without-forwarding` runs a pipeline with a mistake, so that the comparison has something to find: E never looks at the result in R and takes the old value of the register. Loads still make it wait. For the first retired instruction that did something else than on the sequential machine, the program prints one line and ends with status 1. The line has the PC, the word, what it did in the pipeline, and what it should have done: `r0=0006`, `[9]=0003`, `jump 4` or `nothing`.
- When the two machines agree to the end, `without-forwarding` prints the same as `report`. In all of these cases the status is 0.

The stage trace of the steps before does not belong to this output.

You need your code of the step before, and `step` or something like it from the [16-bit CPU](../cpu/step.md).
