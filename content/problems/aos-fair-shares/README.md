---
name: aos-fair-shares
title: Fair shares of a processor, also for those who sleep (virtual runtime)
tags: [operating systems, scheduling]
difficulty: Intermediate
---

## Statement

A backup runs in the background and wants all of the processor. An editor wants it for a moment at each key. The scheduler of the kernel has to be fair to both, and the editor must not wait.

The Linux kernel did this for 16 years with one idea. Each task has a *virtual runtime*: the time that it has run, divided by its weight. The one with the smallest virtual runtime runs next. A task with the weight 2 ages half as fast, and so it runs twice as often.

There is a trap. A task that sleeps does not age. If the editor sleeps for an hour, it is an hour behind when it wakes up, and could take the processor for the whole next hour. So a task that wakes up is *lifted* to where the others are.

Write `schedule(tasks, ticks, lift=True)`. `tasks` is a dictionary from a name to a pair: the weight, a whole number, and the ticks at which the task wants to run, as a set or a `range`. All virtual runtimes begin at 0, and so does the *floor*, a number that follows the slowest task. At each tick, from 0 to `ticks - 1`:

1. A task that wants to run now, and did not want to at the tick before, wakes up. Its virtual runtime becomes the floor, if it is smaller than that.
2. Of the tasks that want to run now, the one with the smallest virtual runtime gets the tick.
3. Its virtual runtime grows by one divided by its weight.
4. The floor becomes the smallest virtual runtime of the tasks that want to run at this tick, if that is greater than the floor.

Return a list with the name of the task that ran at each tick, or `None` where nobody wanted to. With `lift=False`, step 1 is left out.

And write `longest_wait(plan, name, wants)`: the largest number of ticks in a row at which the task wanted to run and did not get the processor. `plan` is a list as `schedule` returns it, and `wants` a set or a `range`.

### Example

First two tasks with the weights 1 and 2. Then the backup and an editor that sleeps for 500 ticks and has a lot to do after that.

```python
always = range(1000)
print(schedule({"a": (1, always), "b": (2, always)}, 9))

tasks = {"backup": (1, always), "editor": (1, range(500, 1000))}
for lift in (True, False):
    plan = schedule(tasks, 1000, lift)
    print(plan.count("backup"), longest_wait(plan, "backup", always))
```

```text output
['a', 'b', 'b', 'a', 'b', 'b', 'a', 'b', 'b']
750 1
500 500
```

Without the lift, the backup stands still for 500 ticks. And in the sum, both have had 500, so a look at the totals would call that perfectly fair.

### Rules

- At equal virtual runtimes, the task that comes first in `tasks` runs.
- A task that is awake at tick 0 wakes up at tick 0.
- If nobody wants to run, the floor stays as it is.
- Count with `fractions.Fraction`. With floating point, ten times 1/10 is not 1, and ties are decided by chance.
- `wants` can be a very long `range`. Ask only whether a tick is in it.

### Hints

<details>
<summary>Hint 1: who wakes up?</summary>

Keep the list of those who were awake at the tick before. At tick 0, it is empty.

</details>

<details>
<summary>Hint 2: the smallest, and the first of several</summary>

`min` with a `key` returns the first one of several that are equal, in the order in which it sees them. With `default=None`, it has an answer for an empty list too.

</details>

<details>
<summary>Hint 3: when is the floor taken?</summary>

After the task has run, and over all who were awake, the one that ran included. The floor never goes down, so it is the larger one of two numbers.

</details>

## Theory

### Why the smallest virtual runtime is fair

As long as all tasks are awake, the one that is furthest behind is moved forward. So the virtual runtimes stay close together: no two of them are ever further apart than one step of $1/w$. If they are about equal to $v$, a task with the weight $w_i$ has run for $w_i v$ ticks. The shares are

$$\frac{w_i v}{\sum_j w_j v} = \frac{w_i}{\sum_j w_j}$$

which is what the weights are meant to say.

### Why the lift goes to the floor, and not further

After the lift, the sleeper is level with the one who is furthest behind. So it runs soon, and then takes turns. That is good for an editor: it sleeps most of the time, and whenever it wakes up, it is among the first.

Why the *larger* of the two numbers? A task that has used more than its share and sleeps for one tick would otherwise lose its debt. It would pay to sleep for a moment, again and again.

## Explanation

The state of the scheduler is one number for each task, and the floor. Nothing is said about time slices, priorities or guesses about who is an editor. That the editor is served well follows from its sleeping.

The kernel does not use fractions. It counts nanoseconds as whole numbers and multiplies them by a factor that belongs to the weight. A step of the `nice` value changes the weight by a factor of about 1.25, so five steps make about three times as much. The tasks lie in a search tree, sorted by their virtual runtime, and the next one is the leftmost.

This scheduler, CFS, was in Linux from 2007. Since 2023 there is another rule for who is next, called EEVDF. The virtual runtime has stayed. New is that a task can also say how *soon* it wants its turn, and not only how much it should get.

The same rule gives out other things too: the lines of a network card, the accesses to a disk, the shares of a container. In networks it is known as fair queueing.

## Afterwards

<details>
<summary>What is the virtual runtime of a task, and how does a scheduler use it?</summary>

The time that it has run, divided by its weight. The task with the smallest one runs next. So each gets a share in proportion to its weight.

</details>

<details>
<summary>What goes wrong if a task that wakes up keeps its old virtual runtime?</summary>

It is far behind all others and runs alone until it has caught up. For the whole time that it has slept, everybody else stands still.

</details>

<details>
<summary>Why does an editor get the processor quickly, although nobody has marked it as important?</summary>

It sleeps most of the time. When it wakes up, it is lifted only to the smallest virtual runtime of the others, so it is among the first to run.

</details>
