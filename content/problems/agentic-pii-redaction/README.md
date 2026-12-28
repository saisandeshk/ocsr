---
name: agentic-pii-redaction
title: Names stay at home (hiding personal data and putting it back)
tags: [agents, privacy]
difficulty: Intermediate
---

## Statement

A letter from a customer goes to a model that runs somewhere else. It should not carry addresses, phone numbers and cards with it. If one blacks them out, the model can no longer tell the two people in the letter apart, and the answer has holes. So each value gets a name instead, `[EMAIL_1]`, `[EMAIL_2]`, and the real values are put back when the answer has come home.

Write a class `Mask`:

- `hide(text)` returns the text with a name in place of each value. The names have the form `[EMAIL_1]`, `[CARD_1]` and `[PHONE_1]`, and each kind is counted from 1. The same value always gets the same name, also in a later call of `hide`.
- `show(text)` puts the values back. A name that was never given out stays as it is.

The patterns for the three kinds are given in `KINDS`. The kinds are looked for in that order, each in the whole text from left to right. What looks like the number of a card is one only if its last digit is right. For that, one goes through the digits from the right and doubles every second one, beginning with the second. From results above 9 one takes away 9. The sum of all digits must be divisible by 10.

### Example

```python
mask = Mask()
print(mask.hide("Ana (ana@x.org, +49 30 1234567) paid with 4111 1111 1111 1111 "
                "for order 1234 5678 9012 3456."))
print(mask.hide("Ana@x.org has sent it to ben@x.org. Card: 4111-1111-1111-1111"))
print(mask.show("Dear [EMAIL_2], [EMAIL_1] says hello. [EMAIL_3]?"))
```

```text output
Ana ([EMAIL_1], [PHONE_1]) paid with [CARD_1] for order 1234 5678 9012 3456.
[EMAIL_1] has sent it to [EMAIL_2]. Card: [CARD_1]
Dear ben@x.org, ana@x.org says hello. [EMAIL_3]?
```

### Rules

- Two addresses are the same if only capitals differ. Two cards or phone numbers are the same if only spaces and hyphens differ. The first form in which it was written is the one that is put back.
- The texts have no such names in them before they are hidden.

### Hints

<details>
<summary>Hint 1: a function as the replacement</summary>

`pattern.sub(f, text)` calls `f` with each match, and puts in what it returns. `m[0]` is the text that was found. If it is no card, return it unchanged.

</details>

<details>
<summary>Hint 2: two dictionaries</summary>

One leads from the kind and the value in its plain form to the name, the other from the name to the value as it was written.

</details>

## Theory

### The check digit

The last digit of a card number is chosen so that the sum comes out right. Hans Peter Luhn of IBM thought of it around 1954. One wrong digit is always noticed, and so are nearly all cases in which two neighbors were swapped. Of numbers that somebody makes up, one in ten passes. Here it keeps the numbers of orders and invoices from being taken for cards.

### Why the same name for the same value

The model has to see that the one who wrote and the one who paid are the same person. It does not need to know who that is. For that, a name of the form `[EMAIL_1]` is enough.

The brackets have a purpose, too. Without them, replacing `EMAIL_1` would also hit the beginning of `EMAIL_12`.

## Explanation

The table with the values never leaves the machine. Whoever has it can undo everything, so it needs the same protection as the letter itself. Lawyers call the hidden text *pseudonymous* and not anonymous: "the mayor of the village, whose wife had the accident" has no address in it, and everybody there knows who is meant.

Patterns find what has a fixed form. Names of people have none, and need a model that recognizes them, best one on your own machine.

A pattern that finds too much does damage as well. If the numbers of orders disappear, nobody can answer the question where the parcel is. After `show`, they are back in the answer, but the model could not have looked them up.

## Afterwards

<details>
<summary>Personal data is hidden before a text goes to a model. Why does one use numbered names instead of blacking it out?</summary>

The model can still see that the same person is meant in two places, and the values can be put back into its answer.

</details>

<details>
<summary>What does the check digit of a card number tell?</summary>

Whether the number was probably written down correctly. One wrong digit is always noticed. It does not say that the card exists.

</details>
