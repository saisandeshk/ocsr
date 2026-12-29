---
name: graph-one-stroke
title: Draw it without lifting the pen (Euler's walk)
tags: [graphs, combinatorics]
difficulty: Intermediate
---

## Statement

Can you draw a figure in one stroke, without lifting the pen and without drawing a line twice? For some figures it works, for others nobody will ever succeed, and a look at the corners tells which is which. The same question decides how a snow plow should drive, how short pieces of DNA are put together, and how to open a lock with the fewest keys pressed.

A figure is a list of lines, and each line is a pair of corners. Write two functions.

- `stroke(lines)` returns the list of corners in the order in which the pen visits them, so that each line is drawn exactly once. If that is impossible, it returns `None`.
- `all_codes(symbols, length)` returns a shortest string that contains every code with this length as consecutive characters. The codes are made of the characters in the string `symbols`. The string has the length $k^n + n - 1$ for $k$ symbols and codes of the length $n$.

### Example

A house with a roof and two diagonals, the seven bridges of Königsberg, and all codes with three binary digits.

```python
house = [(1, 2), (2, 3), (3, 4), (4, 1), (1, 3), (2, 4), (3, 5), (4, 5)]
way = stroke(house)
drawn = {frozenset(line) for line in zip(way, way[1:])}
print(len(way), drawn == {frozenset(line) for line in house}, {way[0], way[-1]})
print(stroke(["AB", "AB", "AC", "AC", "AD", "BD", "CD"]))
codes = all_codes("01", 3)
print(len(codes), len({codes[i:i + 3] for i in range(8)}))
print(len(all_codes("0123456789", 4)))
```

```text output
9 True {1, 2}
None
10 8
10003
```

### Rules

- A line has two different corners. The names of the corners are numbers or strings. A line can be drawn in both directions. Two corners can be connected by several lines, and each of these has to be drawn. The list has at least one line.
- Any correct way is accepted, and any correct string.
- In `all_codes`, the symbols are different from each other, there are at least two of them, and `length` is at least 1.
- 100,000 lines take less than two seconds. A recursion as deep as the number of lines is not possible in Python.

### Hints

<details>
<summary>Hint 1: count at the corners</summary>

Whenever the pen passes through a corner, it uses up two lines there. At which corners can the number of lines be odd?

</details>

<details>
<summary>Hint 2: stuck too early</summary>

Draw on until there is no line left at the corner where you are. If some lines are still missing, go back along your way to a corner that has one, and make a detour from there.

</details>

<details>
<summary>Hint 3: codes as lines</summary>

Take all strings of the length $n - 1$ as corners. The code `abcd` is an arrow from `abc` to `bcd`. What is a way that uses each arrow once?

</details>

## Theory

### The condition is necessary

Call the number of lines at a corner its *degree*. Each time the pen passes through a corner, it comes on one line and leaves on another. So the degree is even at every corner, except perhaps where the pen starts and where it ends. A figure with more than two odd corners cannot be drawn. The number of odd corners is always even, since the sum of all degrees is twice the number of lines. So it is 0 or 2. And the lines have to hang together in one piece.

### The condition is enough

Suppose there are 0 odd corners. Start anywhere and draw until you are stuck. At every other corner that you enter, the number of unused lines was even before, so there is one left to leave on. So you can only get stuck where you started, and what you have drawn is a closed round trip. If lines are missing, then because of the one piece, some corner of the trip has an unused line. All corners still have an even number of unused lines. So start there, draw another round trip, and insert it into the first one. This goes on until all lines are used.

With 2 odd corners, start at one of them. The first way ends at the other, and everything else stays the same.

For arrows the argument is the same, with as many arrows into each corner as out of it. In the graph of the codes, $k$ arrows lead to each corner and $k$ away from it.

## Explanation

The program keeps the way in a stack. From the last corner it draws on. When a corner has no line left, it is taken from the stack and written down. What is written down is the way from its end to its beginning, with all detours at the right place. Each line is touched a fixed number of times, so the time grows like the number of lines.

A lock with four digits and no enter key opens as soon as the last four digits are right. Trying all codes one after the other takes 40,000 keys, but `all_codes` needs only 10,003. Such strings are named after Nicolaas de Bruijn, who described them in 1946.

Leonhard Euler solved the question of the bridges in 1736, and it is seen as the beginning of graph theory. There a walk over each of seven bridges is impossible: all four parts of the city have an odd number of bridges. If one asks for a walk that visits each *corner* once, in place of each line, no fast method is known.

## Afterwards

<details>
<summary>When can a figure be drawn in one stroke?</summary>

If all lines hang together, and at most two corners have an odd number of lines.

</details>

<details>
<summary>Where do you have to start if there are two odd corners?</summary>

At one of the two. The stroke ends at the other.

</details>

<details>
<summary>Why can the number of odd corners not be 1 or 3?</summary>

Each line counts at two corners, so the sum of all degrees is even. With an odd number of odd corners it would be odd.

</details>
