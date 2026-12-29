---
name: fuzz-shrink-input
title: Eleven hundred letters crash it, and two are to blame (delta debugging)
tags: [testing, debugging, fuzzing]
difficulty: Intermediate
---

## Statement

A report comes in: this file of eleven hundred letters crashes the program. Somewhere in it is the reason, and the rest is noise. If you could throw away all that is not needed, the mistake would often be plain to see. This can be done without knowing anything about the program. Cut a piece out and try again. If it still crashes, the piece was not needed.

Write `shrink(data, fails)`. `data` is a `str`, `bytes` or a `list` for which `fails(data)` is `True`. The function `fails` can be asked about any other input. Return a shorter input that is made from `data` by leaving things out, so that

- it still fails, and
- it does not fail any more if any single element is left out of it.

One could try to leave out each element, one after the other. That takes at least as many runs as the input has letters, and a run can take seconds. So begin with large pieces:

1. Begin with pieces of half the length of `data`.
2. Go through the data from the beginning to the end, piece by piece. Leave each piece out, and look whether the rest still fails. If so, go on with the rest, at the same place. If not, keep the piece and go on behind it.
3. Then halve the length of the pieces, and begin again with step 2. With pieces of length 1, repeat step 2 until a whole pass has removed nothing.

### Example

The program crashes if a bracket is closed before any was opened. `runs` counts how often it is started.

```python
def crashes(text):
    global runs
    runs += 1
    depth = 0
    for c in text:
        depth += (c == "(") - (c == ")")
        if depth < 0:
            return True
    return False

runs = 0
report = "f(x) = (a + b) * c; " * 30 + "g(x)) = 1; " + "h(y) = (y); " * 41
print(len(report), repr(shrink(report, crashes)), runs)

def both(numbers):
    global runs
    runs += 1
    return {123, 877} <= set(numbers)

runs = 0
print(shrink(list(range(1000)), both), runs)
```

```text output
1103 ')' 26
[123, 877] 38
```

### Rules

- The result has the type of `data`. `data` itself is not changed.
- The order of what is left stays as it was.
- If the empty input fails, it is the result.
- For the same input, `fails` always gives the same answer.
- If the failure depends on one element among 1,000, at most 60 calls of `fails` are made.
- There may be several results that fulfill both conditions. Any of them is right.

### Hints

<details>
<summary>Hint 1: leaving a piece out</summary>

`data[:start] + data[start + size:]` works for strings, bytes and lists alike. What happens in it if the last piece is shorter than `size`?

</details>

<details>
<summary>Hint 2: at the same place</summary>

After a piece was removed, the next one has moved up to where it was. So `start` moves on only in one of the two cases. Which kind of loop fits to this?

</details>

<details>
<summary>Hint 3: why the last pass is repeated</summary>

An element at the beginning could not be left out as long as another one was there. This other one is gone now. Who tries the first one again?

</details>

## Theory

### What is promised, and what is not

The result is *1-minimal*: no single element can go. It need not be the shortest one that there is. If an input fails with either `"ab"` or `"c"`, the procedure may end with `"ab"`, where neither letter can go alone. To find the shortest one for certain, one would have to try all subsets, and there are $2^n$.

### How many runs it takes

Suppose that one single element is to blame, among $n$. At each length, everything but the piece with this element goes, and what is left is about as long as the piece. So the next pass, with half the length, sees two or three pieces. That makes a few runs for each of the $\log_2 n$ lengths, about 20 for a thousand elements in place of a thousand.

If nearly everything is needed, nothing goes in the large passes, and the last ones look at each element. In the worst case each pass of length 1 removes one element only, and the number of runs grows with the square of $n$. This is rare in practice.

## Explanation

The first idea of many is a binary search: which half fails? It works if one element is to blame. If two are needed and they lie in different halves, neither half fails, and the search is stuck. Leaving out a piece and keeping *all the rest* does not have this problem.

The second trap is to stop after the first pass with length 1. Suppose an input fails as long as no `b` is in it without an `a`. Then the `a` can go only after the last `b` has gone, and if it stands in front of it, that takes a second pass.

Andreas Zeller described this in 1999 for a different use, to find out which of the changes since yesterday broke a program. The list then holds changes and not letters. His version is called `ddmin`, and also tries whether a piece fails by itself.

For inputs with a structure, letters are the wrong unit. If you cut letters out of a program in C, nearly everything that comes out is not C any more. Tools like C-Reduce leave out whole functions, statements and expressions. Hypothesis, for tests in Python, has another trick: it does not shrink the data, but the list of random choices from which the data were made. So the result is always something that the test could have made.

One question must be asked with care: what does "fails" mean? If every crash counts, the procedure can slip from one mistake to another that is easier to reach. So compare the place of the crash as well.

## Afterwards

<details>
<summary>How do you find the part of a large input that causes a crash?</summary>

Leave out pieces and see whether the rest still crashes, first large pieces, then smaller ones. Stop when no single element can go.

</details>

<details>
<summary>Why does a binary search not do?</summary>

If two elements in different halves are needed, neither of the halves fails alone. One has to keep the rest, and not the piece.

</details>

<details>
<summary>Is the result the shortest input that fails?</summary>

Not always. No single element can be left out of it, but there may be a shorter one that is made in another way.

</details>
