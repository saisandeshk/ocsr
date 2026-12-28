---
name: agentic-guardrails-detect-hallucination
title: Every number needs a source (finding inventions)
tags: [agents, evaluation]
difficulty: Intermediate
---

## Statement

A model has read a few reports and writes an answer. It sounds right, and one of the numbers in it stands in none of the reports. Whether a sentence is true is hard for a program to say. But whether a number stands in the source that the sentence names, it can check without any model.

In the answer, `[2]` means the second source. Write `unsupported(answer, sources)`. It returns a list with everything that has no support, as it stands in the answer and in this order:

- each number for which none of the sources that its sentence names has a fitting number, for example `"3.1"`. If the sentence names no source, that is every number in it.
- each mark for which there is no source at all, for example `"[7]"`.

A number of a source fits if it is the same after rounding: it may differ from the number in the answer by at most half a unit of the last digit that the answer gives. So 4.37 fits to 4.4 and to 4, but not to 4.3.

### Example

```python
sources = ["Sales in 2023 were 1,204 units, after 1,117 the year before.",
           "The mean rating is 4.37 of 5."]
answer = ("In 2023, 1,204 units were sold [1]. That is 87 more than before [1]. "
          "Customers gave 4.4 of 5 points [2]. The rating rose by 0.3 [1][2]. "
          "Returns fell to 3.1 percent. Of 100 buyers, 60 come back [7].")
print(unsupported(answer, sources))
print(unsupported("The rating is 4.37 [1].", sources))
```

```text output
['87', '0.3', '3.1', '100', '60', '[7]']
['4.37']
```

### Rules

- `SENTENCE_END` and `NUMBER` are given. A sentence ends where the first one matches, and the second one finds marks and numbers. Commas inside a number separate thousands. Signs and words such as "two" are not looked at.
- A mark belongs to its whole sentence, wherever it stands in it.
- The same number can be in the list several times. No test has a case that lies exactly on the border.

### Hints

<details>
<summary>Hint 1: how exact a number is</summary>

`"4.4"` has one digit behind the point, so half a unit of its last digit is $0.5 \cdot 10^{-1}$. `"1,204"` has none, and half a unit is 0.5.

</details>

<details>
<summary>Hint 2: twice through the sentence</summary>

First collect the numbers of all sources that the sentence names. Then go through its marks and numbers again and compare.

</details>

## Theory

### Check what can be checked

The general question, "is this sentence supported by this text?", needs understanding, and usually [another model](agentic-guardrails-llm-judge-harness), which makes mistakes of its own. Numbers, dates, names and quotations are different. They stand in the source or they do not. A few lines find these cases, in no time and without costs, and wrong numbers are the inventions that do the most harm.

### The mark makes it sharper

If one looked in all sources, any number would be found somewhere as soon as there are enough of them. With the mark, the model has to say where it has it from, and the check is made there.

## Explanation

87 is right, since 1,204 less 1,117 is 87. But it stands nowhere: the model has calculated it, and models calculate badly. If the answer of a calculator is a source as well, 87 has one. So the rule is not that the model may give no new numbers, but that a tool has to have made them.

Some things get past the check. "1,117 units were sold in 2023 [1]" uses two numbers of the source and says something wrong. A list without findings is no proof that everything is right. A list with findings is a good reason to have the sentence written again, together with the remark on what was missing.

"About 1,200 units [1]" is reported, since 1,200 is given to the last digit, and 1,204 is not the same. One can be more generous after words such as "about".

## Afterwards

<details>
<summary>How can a program find invented facts in an answer without understanding it?</summary>

It checks what can be compared: whether each number, name or quotation stands in the source that the sentence names.

</details>

<details>
<summary>What does this check not find?</summary>

Numbers that stand in the source and are used wrongly, for example the sales of the year before given as those of this year.

</details>
