---
name: agentic-replan-after-failure
title: The bridge is closed. Another way from here? (planning and replanning)
tags: [agents, planning, search]
difficulty: Advanced
---

## Statement

An agent has a plan, and the third step fails. It can start over, or do what everybody does on a journey: look for another way *from where it is now*. For that it has to know what the world looks like at this moment, and what each action needs and changes. This is how planning programs have worked since the robots of the 1970s, long before language models.

The world is a set of facts, texts such as `"at home"`. An action is a tuple `(name, needs, adds, removes, cost)` with three sets of facts. It is possible if all that it needs is true. Afterwards, `removes` are no longer true, and `adds` are.

Write two functions.

- `plan(facts, goal, actions)` returns the cheapest list of actions, by their names, after which all facts of the set `goal` are true, or `None` if there is none.
- `reach(facts, goal, actions, attempt)` really acts. It makes a plan and carries out its actions one by one. `attempt(name)` does an action and returns `True` or `False`. If an action works, the facts change. If it fails, they stay as they are. Then this action is never planned again, and a new plan is made from the facts of this moment. Return the pair of whether the goal was reached, and the list of all actions that were attempted.

### Example

From home to the island. The cheapest way is by bike and over the bridge, and the bridge is closed.

```python
actions = [
    ("take the bike", {"at home"}, {"at river"}, {"at home"}, 1),
    ("take the car", {"at home"}, {"at port"}, {"at home"}, 6),
    ("cross the bridge", {"at river"}, {"at island"}, {"at river"}, 1),
    ("row to the port", {"at river", "has oars"}, {"at port"}, {"at river"}, 2),
    ("take the ferry", {"at port"}, {"at island"}, {"at port"}, 3),
]
start, goal = {"at home", "has oars"}, {"at island"}
print(plan(start, goal, actions))
closed = lambda name: name != "cross the bridge"
print(reach(start, goal, actions, closed))
print(reach({"at home"}, goal, actions, closed))
```

```text output
['take the bike', 'cross the bridge']
(True, ['take the bike', 'cross the bridge', 'row to the port', 'take the ferry'])
(False, ['take the bike', 'cross the bridge'])
```

### Rules

- If the goal is true already, the plan is an empty list, and nothing is attempted.
- Costs are above 0. If several plans are equally cheap, any of them is right.
- `reach` ends with `False` when there is no plan any more.
- The sets that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: cities and roads</summary>

Every set of facts is a place, and every possible action is a road to another place, with a cost. What finds the cheapest way?

</details>

<details>
<summary>Hint 2: a set as a key</summary>

A `frozenset` can be the key of a dictionary. An entry of a heap needs something that can be compared if two costs are equal, and a counter between the cost and the set takes care of that.

</details>

<details>
<summary>Hint 3: the second function</summary>

A loop: make a plan, do its first action, and look at what happened. Do you need to make a new plan if the action worked?

</details>

## Theory

### A map that nobody has drawn

With $n$ facts there are $2^n$ possible worlds, far too many to write down. The search draws only the part of the map that it needs: from the present world, it makes those that one action leads to, takes the cheapest, and goes on. This is Dijkstra's algorithm, with the neighbors computed on the way.

### Why not start over?

What has worked stays done. In the last case of the example, the agent stands at the river without oars, and from there no way leads on. If it had known this at home, it would have taken the car. An action that cannot be taken back can close ways that were open before. That is a reason to ask early whether the risky step will work, before the ones that burn the bridges.

## Explanation

`reach` makes a new plan only after a failure. Making one after each step gives the same result, since the rest of a cheapest plan is itself a cheapest plan.

A failed action is removed for good here. In practice there are failures that pass, such as a network that is down, and those deserve [another try](agentic-retry-with-backoff) first. To tell the two apart is worth more than any clever search.

Language models are asked to do both today: to know the actions and to find the way. They are good at the first and unreliable at the second, as soon as a plan has more than a few steps. So some systems let the model write down facts and actions, and leave the search to a program like this one.

## Afterwards

<details>
<summary>What does a planner need to know about an action?</summary>

What has to be true before it, what is true afterwards, what is no longer true, and what it costs.

</details>

<details>
<summary>A step of a plan fails. From where should the new plan start?</summary>

From the world as it is now. What has worked so far is done, and some of it cannot be undone.

</details>
