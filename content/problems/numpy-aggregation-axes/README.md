---
name: numpy-aggregation-axes
title: Which axis disappears?
tags: [numpy, reductions, axes]
difficulty: Beginner
---

## Statement

A class has written several exams, and each exam has several questions. The points stand in one array:

```text
points[student, exam, question]          shape (S, E, Q)
```

Every question about this class is a sum, a mean or a maximum along some of the three axes. `axis=…` names the axes that *disappear*. What you want to have at the end are the axes that stay.

Write four functions, without a loop.

- `total_per_student(points)`: all points of each student, $(S,)$.
- `hardest_question(points)`: a pair `(exam, question)` of plain whole numbers, the question with the lowest mean over all students. Of several equal ones, the first in the order of the exams.
- `best_exam(points)`: for each student the number of the exam in which they got most points, $(S,)$, the first of equal ones.
- `relative(points)`: each number of points minus the mean of that question over all students, $(S, E, Q)$.

### Example

Two students, two exams, three questions.

```python
points = np.array([[[4, 2, 0], [5, 5, 1]], [[2, 2, 2], [1, 3, 1]]])
print(total_per_student(points))
print(hardest_question(points))
print(best_exam(points))
print(relative(points)[0])
```

```text output
[17 11]
(0, 2)
[1 0]
[[ 1.  0. -1.]
 [ 2.  1.  0.]]
```

### Rules

- The three lengths can be equal. Then a wrong axis gives no error, only wrong numbers.
- `points` is not changed.

### Hints

<details>
<summary>Hint 1: say what stays</summary>

For the totals, one number per student should stay. Which axes have to go? `axis` also takes a tuple.

</details>

<details>
<summary>Hint 2: one place in a table</summary>

`argmin` without an axis returns a single number, as if the table were one long line. `np.unravel_index(i, shape)` turns it into a row and a column.

</details>

<details>
<summary>Hint 3: first one step, then the other</summary>

For the best exam you need the points of each student in each exam first, a table $(S, E)$.

</details>

## Theory

### The axis that is named disappears

`points.mean(axis=0)` goes through the students and leaves one number for each exam and question: $(E, Q)$. People often read `axis=0` as "per student" and get the opposite. The safe way is to write the shapes: $(S, E, Q)$ without $S$ is $(E, Q)$.

After a reduction, the axes are counted anew. `points.sum(axis=0)` has the shape $(E, Q)$, and the exams, which were axis 1, are axis 0 now. Counting from the end is not affected by this: the questions are `axis=-1` before and after.

### Means of means

The mean over all axes at once equals the mean of the means here, since every exam has the same number of questions. With exams of different lengths this is no longer so. Then add up points and questions, and divide once.

## Explanation

`relative` needs no `keepdims`: $(S, E, Q)$ and $(E, Q)$ line up at the right end. Subtracting the mean of each *student*, $(S,)$, would need two more axes: `points.mean(axis=(1, 2), keepdims=True)` with the shape $(S, 1, 1)$.

`argmin` and `argmax` return the first of several equal values, which is what the rules ask for.

`int(…)` around the two numbers makes plain Python numbers of them. The array type `np.int64` would work nearly everywhere and shows up in a printed tuple as `(np.int64(0), np.int64(2))`.

With names for the axes, all of this reads better: the package `xarray` lets you write `points.mean("student")`.

## Afterwards

<details>
<summary>An array has the shape (S, E, Q). What does `x.mean(axis=0)` give?</summary>

The mean over the S, for each E and Q: an array of the shape (E, Q). The axis that is named disappears.

</details>

<details>
<summary>How do you find the row and the column of the smallest value in a table?</summary>

`np.unravel_index(table.argmin(), table.shape)`

</details>
