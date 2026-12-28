---
name: research-voyager-add-skill
title: "Voyager: a skill is kept only when it works"
tags: [research, agents]
difficulty: Intermediate
---

## Statement

In 2023, an agent called *Voyager* learned to play Minecraft without anybody training its model. When it managed something, it wrote a small program for it and kept that in a library: first how to chop wood, then how to make planks, which uses the first one, and in the end how to build a pickaxe of diamond. What it could do once, it could always do.

This works only if the library is right. A skill with a mistake spoils all that are built on it. And a new version of an old skill can work by itself and still break others that have relied on the old one.

Write a class `Library`:

- `add(name, skill, check)` takes a skill in, or puts a new version in the place of the one with this name. `skill` is a function that gets the library as its first argument, so that it can run other skills. `check` is a function that gets the library and returns whether the skill works. After the new one is in place, the checks of *all* skills are run. If one of them returns something false or raises an error, the library goes back to how it was before. `add` returns the names of the skills whose checks have failed. If the list is empty, the skill is in.
- `run(name, *args)` runs a skill with these arguments and returns what it returns.
- `names()` returns the names of all skills, in the order in which they first came in.

### Example

```python
def chop(lib, bag):
    bag["wood"] = bag.get("wood", 0) + 1

def planks(lib, bag):
    lib.run("chop", bag)
    bag["wood"] -= 1
    bag["planks"] = bag.get("planks", 0) + 4

def makes(name, item):
    def check(lib):
        bag = {}
        lib.run(name, bag)
        return bag[item] > 0
    return check

lib = Library()
print(lib.add("planks", planks, makes("planks", "planks")))
print(lib.add("chop", chop, makes("chop", "wood")))
print(lib.add("planks", planks, makes("planks", "planks")))

def faster(lib, bag):
    bag["logs"] = 3

print(lib.add("chop", faster, makes("chop", "logs")))
bag = {}
lib.run("planks", bag)
print(bag, lib.names())
```

```text output
['planks']
[]
[]
['planks']
{'wood': 0, 'planks': 4} ['chop', 'planks']
```

### Rules

- With a new version of a skill comes a new check, and it replaces the old one.
- The failed checks are named in the order of `names()`, and a new skill comes last.
- Running a skill that is not there is a `KeyError`. An error in a skill reaches whoever has called `run`.
- A new version keeps the place of the old one.

### Hints

<details>
<summary>Hint 1: going back</summary>

Keep a copy of the dictionary before you change it. If a check fails, put the copy back.

</details>

<details>
<summary>Hint 2: an error counts as no</summary>

A check that runs a missing skill raises a `KeyError`. Run each check inside `try`, and catch `Exception`.

</details>

## Theory

### Why programs, and not notes?

An agent could also write down in words how it has done something. Next time, it would have to understand these words and do every step again, and each step can go wrong. A program does it in the same way each time, and costs no call of the model. A skill that is built from three others is one line for each.

### Why all checks?

In the example, the new `chop` passes its own check. But it puts `logs` into the bag, and `planks` needs `wood`. Only the check of `planks` notices it. People who write programs know this from their tests: all of them run after each change, since nobody can tell from a change alone what hangs on it.

## Explanation

The first call fails although `planks` is right, since `chop` is missing at that point. In the order of learning, simple things come first. Voyager had a part of its own for that: it looked at what the agent could do and what it had in its bag, and proposed the next task: one that was new, and within its reach.

To find a skill again among hundreds, Voyager compared the meaning of the task with a description of each skill. For small libraries, [the words](agentic-tool-selection) will do.

Today, agents that write programs have folders with instructions and scripts for tasks that come up again. The same questions come with them. Who checks that they still work? And what happens to the others if one of them changes?

If there are many skills, running all checks takes long. Then one notes which skill has called which, and runs only the checks of those that depend on the changed one.

## Afterwards

<details>
<summary>An agent saves a program as a new skill. What has to be checked before that?</summary>

That it works, and that all skills that are already there still work. A new version can be right by itself and break others that rely on the old one.

</details>

<details>
<summary>What does an agent gain from keeping skills as programs and not as notes?</summary>

A program does the same thing each time, without a call of the model, and other skills can be built on it.

</details>
