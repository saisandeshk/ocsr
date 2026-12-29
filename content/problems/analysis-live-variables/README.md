---
name: analysis-live-variables
title: Which value will still be read? (live variables)
tags: [program analysis, dataflow, compilers]
difficulty: Intermediate
---

## Statement

A processor has a few registers, and a program has hundreds of variables. Two variables can share a register if they are never needed at the same time. An assignment whose value nobody reads can be left out. For both, a compiler has to know at each place of a program which values may still be read later. Such a variable is called *live*.

The program is a list of instructions. Each is a tuple `(target, reads, following)`:

- `target` is the variable that gets a new value, or `None`,
- `reads` is a tuple of the variables that it reads, before it writes,
- `following` is a tuple with the numbers of the instructions that may come next. A branch has two of them, and the end has none.

Write two functions.

- `live_after(program)` returns a list with one set for each instruction: the names of the variables that are live right after it. A variable is live there if *some* way through the program from there reads it before it gets a new value. For the instruction $i$ this means

$$\text{after}_i = \bigcup_{j \,\in\, \text{following}_i} \text{before}_j \qquad \text{before}_i = \text{reads}_i \cup (\text{after}_i \setminus \{\text{target}_i\})$$

- `removable(program)` returns the numbers of the instructions that can go, in rising order. An instruction can go if its target is not live after it. Once it is gone, what it has read may be read by nobody else, so look again until nothing more is found.

### Example

A loop adds up numbers. The instructions 1 and 2 have no part in it.

```python
program = [
    ("i", (), (1,)),            # 0  i = 0
    ("a", ("n",), (2,)),        # 1  a = n * n
    ("b", ("a",), (3,)),        # 2  b = a + 1
    ("s", (), (4,)),            # 3  s = 0
    (None, ("i", "n"), (5, 7)), # 4  if i < n go to 5, else to 7
    ("s", ("s", "i"), (6,)),    # 5  s = s + i
    ("i", ("i",), (4,)),        # 6  i = i + 1, go to 4
    (None, ("s",), ()),         # 7  return s
]
for i, live in enumerate(live_after(program)):
    print(i, sorted(live))
print(removable(program))
```

```text output
0 ['i', 'n']
1 ['a', 'i', 'n']
2 ['i', 'n']
3 ['i', 'n', 's']
4 ['i', 'n', 's']
5 ['i', 'n', 's']
6 ['i', 'n', 's']
7 []
[1, 2]
```

Only instruction 2 has a target that is not live after it. Without it, nobody reads `a`, and instruction 1 goes too. Five names occur in the program, and never more than three of them are live at once. Here, three registers are enough.

### Rules

- After an instruction with nothing in `following`, no variable is live.
- An instruction that is removed no longer reads anything. Its place in the list stays, so all numbers keep their meaning, and the way through the program leads across it as before.
- An instruction with the target `None` is never removed. It prints, returns or jumps.
- An instruction that nothing leads to is treated like every other one.
- An empty program gives empty lists. The program that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: a circle of questions</summary>

What is live after 6 depends on what is live before 4, and through 5 this depends on 6 again. You cannot compute one of them first. What happens if you begin with empty sets everywhere, and apply both formulas again and again?

</details>

<details>
<summary>Hint 2: when to stop</summary>

The sets can only grow, and there are only so many names. So there comes a round in which nothing changes. In which direction should a round go through the list, so that news travels far in one round?

</details>

<details>
<summary>Hint 3: taking an instruction out</summary>

In a copy of the program, put `(None, (), following)` in its place. Then `live_after` can be asked again.

</details>

## Theory

### Why beginning with nothing gives the right answer

The two formulas say what must hold in the end. They do not say how to get there, and in a loop they can have several solutions. Take a loop in which nobody reads or sets `x`. "x is live nowhere" fulfills both formulas. "x is live everywhere in the loop" does too: each instruction says so because the next one does, and the last one because the first one does.

One wants the smallest solution, in which each name has a real read as its reason. Whoever starts with empty sets finds it: in the first round, only real reads get in, and in each later round only what follows from them.

The rounds end, because no set ever loses a name. With $n$ instructions and $v$ names there are at most $n \cdot v$ additions.

### "May" and "must"

The analysis does not know which way a branch goes, so it counts both. For `if False: print(x)` it says that `x` is live, though it never is. This error is on the safe side. A value that is kept without need costs a register. One that is thrown away and then read would be a wrong program.

## Explanation

The new `before` set is compared with the old one, and the rounds go on until a whole round has changed nothing. The rounds run backward, because news travels backward here: a read makes the variable live *above* it. If all jumps lead forward, one round is enough, and a second one notices that nothing changes.

The order inside the formula matters. In `s = s + i`, the target is taken out first and the reads are put in afterwards. The other way around, `s` would not be live before the line that reads it.

A counter such as `k = k + 1` in a loop stays, even if nobody else reads `k`. It reads its own value from the round before, so it is live. Compilers find this case by asking the other way around: they mark what returns, prints or stores, then everything that those need, and throw away all that has no mark.

The same frame serves many questions. For *reaching definitions* (which assignments may have made this value?) the information flows forward. For *available expressions* (was this computed on every way here?) one starts with full sets and takes the intersection. Only the two formulas change.

## Afterwards

<details>
<summary>When is a variable live at a place in a program?</summary>

If some way from there reads it before it gets a new value.

</details>

<details>
<summary>Why does one repeat the formulas until nothing changes, and why does that end?</summary>

In a loop, each set depends on the others in a circle. Starting from empty sets, the sets only grow, and there are only so many names.

</details>

<details>
<summary>A variable is live before the first instruction of a program. What does that tell you?</summary>

There may be a way on which it is read before it ever got a value. It is an input of the program, or a mistake.

</details>
