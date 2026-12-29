---
name: logic-cards-to-turn
title: Which of the four cards do you have to turn over? (if and then)
tags: [logic, implication]
difficulty: Beginner
---

## Statement

Four cards lie on a table. Each has a letter on its front and a number on its back. You see `E`, `K`, `4` and `7`. Somebody claims: *if there is a vowel on the front, then there is an even number on the back.* Which cards do you have to turn over to find out whether that is true for all four?

Most people say `E`, or `E` and `4`. In the experiment that made these cards famous, about one person in ten was right. The answer is a matter of looking at each card and asking whether what is hidden could break the claim.

Write three functions. A rule is a function `rule(front, back)` that says whether a card fulfills it. A card is a tuple of the side that you see and what stands on it, such as `("front", "E")` or `("back", 7)`. `fronts` and `backs` are lists of everything that may stand on a front and on a back.

- `implies(p, q)` returns whether "if `p`, then `q`" is true for two truth values.
- `state(rule, card, fronts, backs)` returns `"kept"` if the card fulfills the rule whatever is on its hidden side, `"broken"` if it breaks the rule in any case, and `"open"` if it depends on the hidden side.
- `must_turn(rule, cards, fronts, backs)` returns the positions of the cards that you have to turn over to find out whether all cards fulfill the rule, in increasing order.

### Example

The question from above, with ten letters and ten numbers. Then the same question about people in a bar: whoever drinks beer has to be 18 or older.

```python
letters, numbers = list("ABCDEFGHIK"), list(range(10))
rule = lambda letter, number: implies(letter in "AEIOU", number % 2 == 0)
cards = [("front", "E"), ("front", "K"), ("back", 4), ("back", 7)]
print([state(rule, card, letters, numbers) for card in cards])
print(must_turn(rule, cards, letters, numbers))

law = lambda drink, age: implies(drink == "beer", age >= 18)
people = [("front", "beer"), ("front", "cola"), ("back", 25), ("back", 16)]
print(must_turn(law, people, ["beer", "cola"], range(100)))
```

```text output
['open', 'kept', 'kept', 'open']
[0, 3]
[0, 3]
```

### Rules

- If one of the cards is `"broken"`, the claim is false already, and `must_turn` returns an empty list.
- Every pair of a front and a back is possible.
- `fronts` and `backs` have at least one entry each.
- `implies` returns `True` or `False`, and nothing else.

### Hints

<details>
<summary>Hint 1: when is a promise broken?</summary>

"If it rains, I bring you home." On which of these four days did I break it: rain and brought home, rain and not brought, dry and brought, dry and not?

</details>

<details>
<summary>Hint 2: try everything that could be there</summary>

For a card with a visible front, go through all backs and ask the rule each time. How does a list of truth values tell you which of the three states it is?

</details>

<details>
<summary>Hint 3: the hidden side of 7</summary>

`7` is not even. If there is a vowel on the front, the rule is broken. What about `4`, with a vowel, and with a consonant?

</details>

## Theory

### The two cards

"If $P$, then $Q$" is false in one case only: $P$ is true and $Q$ is false. So a card can break the rule only if it has a vowel *and* an odd number. Whoever sees `E` knows that $P$ is true and has to look at $Q$. Whoever sees `7` knows that $Q$ is false and has to look at $P$. On the other two cards, one half of the only bad case is already excluded.

### Two sentences that say the same, and one that does not

Turn the sentence around and deny both parts: *if the number is not even, then the letter is no vowel.* It is false in the same single case, so it is the same sentence. This is the *contrapositive*. It makes plain why the `7` counts.

Only turned around, *if the number is even, then the letter is a vowel*, it is another sentence, the *converse*. For this one you would have to turn `K` and `4`. Whoever chooses the `4` has read the converse into the sentence.

## Explanation

In code, "if P, then Q" is `not p or q`. For real truth values, `p <= q` does the same, and it is hard to read.

`state` does not use what the rule looks like. It only asks for all cases, so it works for "exactly one of the two" or for "the number is larger than the position of the letter" as well. This is what a program does that checks a condition with incomplete knowledge: it answers yes, no, or not known yet.

The experiment is by Peter Wason, from 1966. In the version with beer and age, about three out of four people were right, although it is the same question. We are good at finding people who break a rule, and not so good at truth tables. If a condition in your program is hard to think through, put it into words about people.

## Afterwards

<details>
<summary>In which case is "if P, then Q" false?</summary>

Only if P is true and Q is false. If P is false, the sentence is true, whatever Q is.

</details>

<details>
<summary>What is the contrapositive of "if P, then Q", and what is the converse?</summary>

The contrapositive is "if not Q, then not P", and it says the same. The converse is "if Q, then P", and it is another claim.

</details>

<details>
<summary>"All failed requests are in the log." You see a log entry and a request that is not in the log. Which one do you check?</summary>

The request that is not in the log: it must not have failed. The entry in the log says nothing, since others may be there too.

</details>
