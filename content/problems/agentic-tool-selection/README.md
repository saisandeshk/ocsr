---
name: agentic-tool-selection
title: Two hundred tools, and room for five (tool search)
tags: [agents, tools, retrieval]
difficulty: Intermediate
---

## Statement

Every tool of an agent needs a description that the model reads in each step. With 200 tools, that is more text than the task, and the model picks the wrong one more often, or invents one that sounds right. So one shows it only a few, those that go with the request, and has to find out which these are.

The words tell it. A word that stands in nearly every description, such as `the` or `file`, says little. One that stands in a single one says a lot. With $N$ tools of which $n_w$ have the word $w$ in their description, it counts

$$\text{weight}(w) = \ln \frac{N}{n_w}$$

A tool gets the sum of the weights of all words that stand both in the request and in its description, each word once.

Write two functions. `tools` is a dictionary from name to description.

- `choose(request, tools, k)` returns the names of the `k` tools with the highest scores, the best one first. Tools with the score 0 are left out, so there can be fewer.
- `enough(cases, tools)` answers how many one has to show. `cases` is a list of pairs `(request, name)` with the tool that would be right. Return the smallest `k` for which the right one is among the chosen for every case, or `None` if no `k` is enough.

### Example

```python
tools = {
    "read_file": "read the text of a file",
    "write_file": "write text to a file",
    "send_mail": "send a mail with a file to a person",
    "convert_money": "convert an amount of money to another currency",
    "weather": "the weather of a place on a day",
}
print(choose("what is the weather in Rome", tools, 2))
print(choose("read the file and send it to Ana", tools, 3))
cases = [("send the file to Ben", "send_mail"), ("read the file", "read_file"),
         ("save the text in a file", "write_file")]
print(enough(cases, tools), enough([("dollars to euros?", "convert_money")], tools))
```

```text output
['weather', 'read_file']
['read_file', 'send_mail', 'write_file']
2 3
```

### Rules

- Words are the runs of letters and digits, in lower case: `re.findall(r"\w+", text.lower())`. Those of the name of a tool do not count.
- Of tools with equal scores, the one that comes first in the dictionary is the better one.
- Scores that differ only by rounding are equal: round them to 9 digits.

### Hints

<details>
<summary>Hint 1: sets of words</summary>

If each description is a set of words, the words in common are an intersection, and $n_w$ is how many of the sets have the word.

</details>

<details>
<summary>Hint 2: the place of the right one</summary>

For one case, the smallest `k` is the place of its tool in the full list. What is it for all cases together?

</details>

## Theory

### Why the logarithm of a quotient?

A word in all $N$ descriptions has the weight $\ln 1 = 0$, and does not count. A word in half of them has 0.69, whatever $N$ is. A word in one of 200 has 5.3. So one rare word counts for as much as eight that half of the descriptions have. This is called *inverse document frequency*, and search engines have lived on it for decades.

### Which number to choose

With a larger `k`, the right tool is nearly always there, and the model has more to read and more to confuse. With a smaller one, it may be missing, and then the model cannot do its task at all, however good it is. The second mistake is the worse one. So one takes requests from real life, looks up which tool was right, and measures. If it needs 60 of 200, the search is not good enough, or the descriptions are.

## Explanation

The last case of the example shows the limit: "dollars to euros" shares only the word `to` with the right tool, and `write_file` and `send_mail` have it as well. Words that mean the same do not meet. Real systems compare [meanings and words together](agentic-reciprocal-rank-fusion). Often it helps more to write better descriptions: "convert money between currencies, such as dollars and euros".

Another way is to give the model one tool that finds tools. It then asks with its own words, and can ask again.

Whatever is chosen, the call has to be compared with the list. Models invent names that do not exist, and more so the more they have seen of similar libraries. The paper on Gorilla, a model for calling programs, counted this as a mistake of its own and found it in a large share of all wrong calls.

## Afterwards

<details>
<summary>Why not show an agent all tools that there are?</summary>

Their descriptions take up room in every step, and with many similar ones the model picks the wrong one or invents one.

</details>

<details>
<summary>Why does a rare word count for more than a frequent one when one searches?</summary>

It narrows the choice down. A word that stands in every description says nothing about which one is meant.

</details>
