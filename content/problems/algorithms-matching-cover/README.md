---
name: algorithms-matching-cover
title: As many pairs as possible, and the reason why not more (bipartite matching)
tags: [graphs, matching, duality]
difficulty: Intermediate
---

## Statement

People and shifts, machines and jobs, patients and donors: each person can do some of the tasks, each task needs one person, and one wants as many pairs as possible. Whoever gives each person the first free task soon gets stuck, with somebody left over and only taken tasks that they could do. Then somebody else has to move. And if at the end still not everybody has a task, one would like to know the reason.

`near` is a list with one entry for each person: `near[i]` is the list of the tasks that person $i$ can do, as numbers from 0. Write

- `largest_matching(near)`: a list `partner` with one entry for each person: the number of the task, or `None`. No task is given twice, and as many people as possible have one.
- `smallest_cover(near, partner)`: takes such a largest matching and returns `(people, tasks)`, two sets that together *cover* everything: for each person $i$ and each task $j$ in `near[i]`, $i$ is in `people` or $j$ is in `tasks`. The two sets together have exactly as many members as there are pairs.

The cover is the reason. Every pair of any matching contains one of its members, and no member is in two pairs. So no matching has more pairs than a cover has members.

### Example

Three people who all find a task, if the first one does not keep task 0. Then five people, of whom three can do only the tasks 0 and 1.

```python
near = [[0, 1], [0], [1, 2]]
partner = largest_matching(near)
people, tasks = smallest_cover(near, partner)
print(partner, sorted(people), sorted(tasks))
near = [[0, 1], [0, 1], [0, 1], [0, 2, 3], [3, 4]]
partner = largest_matching(near)
people, tasks = smallest_cover(near, partner)
print(sum(j is not None for j in partner), sorted(people), sorted(tasks))
```

```text output
[1, 0, 2] [0, 1, 2] []
4 [3, 4] [0, 1]
```

In the second case, everything that can be done involves the tasks 0 and 1 or the people 3 and 4. That makes four, so five pairs are impossible.

### Rules

- Any largest matching will do, and so will any cover with the right number of members.
- `near[i]` may be empty, and so may `near`. Task numbers can have gaps. No task stands twice in a list.
- `smallest_cover` has to work for every largest matching, not only for those of your own function.
- 300 people with a few tasks each are tested. Trying all combinations is out of the question.
- `near` and `partner` are not changed.

### Hints

<details>
<summary>Hint 1: ask the one who has the task</summary>

Person 1 wants task 0, and person 0 has it. Can person 0 find another task? That is the same question again, for another person. How do you make sure that nobody is asked twice in the same search?

</details>

<details>
<summary>Hint 2: when is a person left over for good?</summary>

One search for each person is enough. Whoever finds no place in their search will not find one later, after others have moved.

</details>

<details>
<summary>Hint 3: the cover</summary>

Start at all people without a task. From a person, go to every task that they can do, and from a task to the person who has it. Mark everybody and everything that you reach. Which people and which tasks make up the cover, those that are marked or those that are not?

</details>

## Theory

### A chain of moves

Suppose person $a$ has no task and wants $t_1$, which $b$ has. $b$ could take $t_2$, which $c$ has, and $c$ could take $t_3$, which is free. If all three move, there is one more pair, and nobody has lost anything. Such a chain is called an *augmenting path*.

If there is no such chain from anybody, the matching is the largest. The cover proves it.

### Why the marks give a cover

Start from everybody without a task and follow the possible chains, as in the third hint. Let $P$ be the people that are reached, and $T$ the tasks that are reached. The cover consists of the people *not* in $P$ and of the tasks in $T$.

*It covers everything.* If person $i$ is in $P$, all tasks in `near[i]` are reached, so they are in $T$. If not, $i$ is in the cover.

*It has one member for each pair.* A person who is not in $P$ has a task, or they would have been a start. A task in $T$ is taken, or there would be a chain. And no pair has two members: if its task is reached, so is its person, who is then not in the cover. So each member belongs to a pair of its own, and the cover has at most as many members as there are pairs. It cannot have fewer, because it has to cover each pair.

This is König's theorem: in a graph with two sides, the largest matching and the smallest cover have the same size.

## Explanation

The search asks for each person once, and each time looks at every possible pair at most once. So the time is the number of people times the number of possible pairs. The method of Hopcroft and Karp looks for many chains at the same time, the shortest ones first, and needs only about the square root of that many rounds.

What often goes wrong is the set of tasks that have been asked for already. Without it, two people who want each other's task ask in a circle forever. If it is never emptied, the next person is told "no" for tasks that could be made free by now.

The cover is the useful half when the answer is disappointing. "One person has no task" sounds like a fault of the program. "These three people can do only these two tasks" says what to change. This is a case of a general rule: a maximum on one side, a minimum on the other, and equality at the best point. It holds for flows in networks and for linear programs as well. For pairs within a single group, such as roommates, the largest matching can be smaller than the smallest cover: three people who all like each other form one pair, and a cover needs two.

## Afterwards

<details>
<summary>All tasks that a person can do are taken. How can there still be room?</summary>

Somebody who has one of them may be able to take another one, perhaps after a third person has moved. Such a chain that ends at a free task makes one more pair.

</details>

<details>
<summary>How do you prove that no matching has more than 4 pairs?</summary>

Name 4 people or tasks such that every possible pair contains one of them. Each of them can be in one pair only.

</details>

<details>
<summary>How do you find this proof when the matching is finished?</summary>

Follow the chains from everybody who has no task. The tasks that are reached and the people who are not reached make up the cover.

</details>
