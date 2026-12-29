---
name: construction-mutation-testing
title: Would your tests notice a mistake? (mutation testing)
tags: [software construction, testing]
difficulty: Intermediate
---

## Statement

All tests pass, and they run every line of the program. Does that mean they are good? A test may run a line and never look at what came out. There is a direct way to find out: put a small mistake into the program, and see whether a test fails. If none does, you have found a gap in the tests. A program with such a mistake is called a *mutant*. The test *kills* it, or the mutant *survives*.

Write three functions.

- `mutants(source)` gets the text of a Python program, and returns a list with one pair `(line, text)` for each possible mistake: the number of the changed line, counted from 1, and the whole program with this one change. A sign or word that is a key of the given dictionary `SWAP` is replaced by its value, such as `<` by `<=`, `+` by `-` and `and` by `or`. A whole number is replaced by the next one. Texts and comments stay.
- `survivors(source, check)` returns the pairs of those mutants that survive. `check(names)` is the test: it gets a dictionary with all names that the program has defined, and raises an error if something is wrong.
- `check_shipping(names)` is such a test, for this program, which stands ready as the text `SHIPPING`. Write one that no mutant survives.

```python
def shipping(total, member):
    if total >= 50 or (member and total >= 20):
        return 0
    return 5
```

### Example

This test runs every line of `shipping`, and has a member as well:

```python
def check(names):
    shipping = names["shipping"]
    assert shipping(100, False) == 0
    assert shipping(10, False) == 5
    assert shipping(30, True) == 0

print(len(mutants(SHIPPING)))
for line, text in survivors(SHIPPING, check):
    print(line, text.splitlines()[line - 1].strip())
```

```text output
8
2 if total > 50 or (member and total >= 20):
2 if total >= 51 or (member and total >= 20):
2 if total >= 50 or (member or total >= 20):
2 if total >= 50 or (member and total > 20):
2 if total >= 50 or (member and total >= 21):
```

Five of the eight mutants survive. Four of them live at a border: nobody has asked what happens for exactly 50 or 20. The third one gives free shipping for 30 to somebody who is no member, and nobody has asked for that either.

### Rules

- The mutants come in the order in which the changed places stand in the text. Apart from the change, the text stays exactly as it was, with all its spaces and comments.
- `tokenize` from the standard library decides what is a sign, a word or a number. So the `<` in `<<`, the `+` in `+=` and the `-` in `->` do not count, and neither do numbers such as `1.5`.
- To run a program, use `exec` with a new dictionary each time. This dictionary is what `check` gets.
- A mutant is killed if any error is raised, of whatever kind, by `check` or while the program itself runs.
- If the test does not pass for the program as it is, `survivors` raises a `ValueError`.
- `check_shipping` must pass for every right version of `shipping`, however it is written. `total` is a whole number.
- No program in the tests runs forever, also not after a change.

### Hints

<details>
<summary>Hint 1: where is the sign?</summary>

`tokenize.generate_tokens(io.StringIO(source).readline)` goes through the text piece by piece. Each piece has a `type`, a `string`, and `start` and `end`, which are pairs of a line (from 1) and a column (from 0). With these you can cut the line and put something else in between.

</details>

<details>
<summary>Hint 2: one function for "does it pass?"</summary>

The program itself and all mutants are treated in the same way: a new dictionary, `exec`, `check`, and an answer that is true if no error came. Write this once.

</details>

<details>
<summary>Hint 3: a test that kills</summary>

Take the mutant with `> 50`. For which values of `total` does it give another answer than `>= 50`? There is only one. Which value shows the difference for `51`? Go through all eight like this. Four assertions are enough.

</details>

## Theory

### What it shows that coverage does not

Coverage counts which lines a test has *run*. The test in the example has full coverage and misses five mistakes of eight. Killing a mutant takes three things: the test has to reach the changed place, the change has to make a difference there, and this difference has to arrive at something that the test compares. Coverage asks only for the first.

The small changes stand for real mistakes. A border that is off by one, an `and` for an `or`, a wrong sign: these are the mistakes that people make. And a test that notices such a small difference will notice most larger ones too.

### Mutants that cannot be killed

Some changes are no mistakes. In a search for the largest number, `if x > best: best = x` and `if x >= best: best = x` give the same result for every list. No test can tell them apart. Such mutants are called *equivalent*. Whether a mutant is one cannot be decided by a program in general, so a person has to look at the survivors. That is why nobody should demand that all are killed.

## Explanation

The changes are made in the text and not in a syntax tree. So the mutant looks exactly like the original apart from one place, and one can show it to somebody. `tokenize` keeps texts and comments out of it, which a search with `replace` would not.

The new dictionary for each run matters. If two mutants shared one, a function that one of them has defined would still be there for the other.

Two things are left out here. A changed loop such as `i = i - 1` may never end, so real tools stop a mutant after some time and count it as killed. And the whole test suite runs again for each mutant, which is slow. So tools run only the tests that reach the changed line, and stop at the first that fails.

mutmut and Cosmic Ray do this for Python, PIT for Java and Stryker for JavaScript. A good way to use them is on the lines that were changed today, and not on the whole program.

## Afterwards

<details>
<summary>What does mutation testing measure that coverage does not?</summary>

Whether the tests would notice a mistake. Coverage only says that a line was run, not that anybody looked at the result.

</details>

<details>
<summary>Which inputs does a test need for a condition such as total >= 50?</summary>

The border itself and the value beside it: 50 and 49. With 100 and 10, a border at the wrong place goes unnoticed.

</details>

<details>
<summary>A mutant survives, however many tests you add. What can be the reason?</summary>

It may be equivalent: the change makes no difference for any input. Then it is no gap in the tests.

</details>
