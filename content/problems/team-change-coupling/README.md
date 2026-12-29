---
name: team-change-coupling
title: Which files change together, across the borders of teams? (change coupling)
tags: [architecture, software-engineering, data-analysis]
difficulty: Intermediate
---

## Statement

Two teams work on two services that do not know each other. No import, no call leads from one to the other. And still, nearly every time that one team changes the price list, the other one has to change the invoice. Each of these changes needs a meeting. No diagram shows this. The history of the source code does.

A *commit* is a set of files that were changed together. `owner` is a dictionary from the file to the team it belongs to. From these two, you can find out where the borders between the teams are in the wrong place.

- `crossings(commits, owner)` returns the number of commits that touch files of more than one team. Each of these needs an agreement.
- `hidden_ties(commits, owner, least, largest)` returns the pairs of files of different teams that often change together. The result is a list of triples `(a, b, share)` with `a < b`. The share is the number of commits with both files, divided by the number of commits with at least one of them. Only pairs with at least `least` common commits are included. Commits with more than `largest` files are left out completely, for the counts as well. The largest share comes first, and equal ones are in alphabetical order.
- `best_move(commits, owner)` answers: if a single file is given to another team, which one saves the most crossings? Return `(file, team, saved)`, or `None` if no such change saves anything. Among equal ones, take the first in alphabetical order, first by the file and then by the team.

### Example

```python
owner = {"prices.py": "shop", "cart.py": "shop", "search.py": "shop",
         "invoice.py": "office", "tax.py": "office", "letter.py": "office"}
commits = [
    {"prices.py", "tax.py"}, {"prices.py", "tax.py", "invoice.py"},
    {"tax.py", "prices.py"}, {"cart.py", "search.py"}, {"cart.py", "search.py"},
    {"invoice.py", "prices.py"}, {"letter.py", "invoice.py"},
    {"prices.py", "cart.py"}, set(owner),
]
print(crossings(commits, owner))
for a, b, share in hidden_ties(commits, owner, least=2, largest=5):
    print(a, b, round(share, 2))
print(best_move(commits, owner))
```

```text output
5
prices.py tax.py 0.6
invoice.py prices.py 0.33
('prices.py', 'office', 3)
```

All five crossings contain the prices. If the office takes them over, four of these agreements are no longer needed, and there is a new one about the cart. The last commit touched all files, perhaps because of a new formatting, and says nothing about ties.

### Rules

- Each file in a commit has an owner. No commit is empty.
- `best_move` considers all commits, also the large ones, and only teams that own at least one file at present.
- The history can be long. For `best_move`, do not count all crossings anew for each possible move.
- `commits` and `owner` are not changed.

### Hints

<details>
<summary>Hint 1: what does one move change?</summary>

A crossing disappears if all *other* files of the commit belong to the new team. And a commit that needed no agreement so far becomes a crossing if it contains the file together with others of its old team.

</details>

<details>
<summary>Hint 2: two counters</summary>

Go through the commits once. For each file in it, note for which team the move would save this commit, or that every move of this file would cost one. In the end, compare the two numbers.

</details>

## Explanation

A shared change is the strongest sign that two things belong together, stronger than a call. A call may stay the same for years. If two files change together again and again, there is knowledge that both of them contain: a format, a rule, a list of kinds. The right answer is often not to move a file, but to put this knowledge into one place and let the other side ask for it.

The borders of teams and the borders of programs come to resemble each other. Conway noticed this in 1968: an organization that designs a system produces a design whose structure is a copy of its communication. Two people in one team talk to each other in passing and change both sides at once. Two teams need an appointment, and so a fixed interface develops between them, whether it fits there or not. One can use this and cut the teams in the way in which one wants to have the system.

The data has traps. Large commits distort everything: a new year in all headers ties each file to every other one. That is what `largest` is for. If people put unrelated things into one commit, ties appear that do not exist. If a team puts each file into a commit of its own, real ones disappear, and one has to take the commits of a whole ticket together. And across several repositories, one does not see anything without a common number of the task.

A high share is not bad as such. A file and its test always change together, and should. That is why only pairs across a border are in the list here. Within a team, it only becomes a problem if they lie far apart in the program, contrary to what [the dependencies in the code](arch-coupling) say.

## Afterwards

<details>
<summary>What does it mean if two files are often changed together though neither uses the other?</summary>

Both contain the same knowledge, for instance a format or a rule. It would be better to have it in one place.

</details>

<details>
<summary>What does Conway's law say?</summary>

The structure of a system copies the communication of the organization that builds it. Where teams have a border, the program gets one too.

</details>

<details>
<summary>Why are very large commits left out when looking for files that belong together?</summary>

They tie each file to every other one, though the only reason was a new formatting, for example.

</details>
