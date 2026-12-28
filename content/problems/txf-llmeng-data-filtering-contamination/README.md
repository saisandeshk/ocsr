---
name: txf-llmeng-data-filtering-contamination
title: Which pages are worth reading?
tags: [data, language-models, strings]
difficulty: Intermediate
---

## Statement

A language model reads the web, and most of the web is not worth reading: menus, price lists, texts that end in the middle, pages made for search engines. Nobody can look at billions of pages. So one throws out what looks wrong by a handful of rules that a program checks in microseconds. Each rule is crude, and together they do most of the work.

A *word* is what `split()` gives, and lines without any word do not count. A page has these faults, with their names, in this order:

| fault | a page has it if |
| --- | --- |
| `"length"` | it has fewer than 50 or more than 100,000 words |
| `"word length"` | the mean length of a word is below 3 or above 10 signs |
| `"symbols"` | fewer than 80 % of its words contain a letter |
| `"cut lines"` | more than 30 % of its lines end with `...` or `…` |
| `"lists"` | more than 90 % of its lines begin with `-`, `*` or `•` |
| `"stop words"` | it contains fewer than two different ones of `the`, `be`, `to`, `of`, `and`, `that`, `have`, `with` |

- `faults(page)` returns the list of the names of all faults that a page has.
- `clean(pages)` goes through pages once and returns the pair of the pages without any fault, as a list, and a dict that says for each fault how many pages it has thrown out *alone*, that is, without any other fault. All six names are in the dict.

### Example

```python
story = "The old man had to walk with his dog to the end of the road and back. " * 4
menu = "\n".join(["- Home", "- News", "- Contact"] * 20)
codes = "4711 0815 A1 99 ## 17 " * 12 + "and the "
pages = [story, menu, codes, "The dog and the man went home."]
for page in pages:
    print(faults(page))
kept, alone = clean(iter(pages))
print(len(kept), {name: count for name, count in alone.items() if count})
```

```text output
[]
['symbols', 'lists', 'stop words']
['word length', 'symbols']
['length']
1 {'length': 1}
```

### Rules

- Stop words count in capital letters too, but only as a whole word without any sign attached: `The` counts, `the,` does not.
- Spaces at the start and the end of a line do not matter.
- A page without a word has the faults `"length"` and `"stop words"` only.
- `pages` can be a generator that never fits into memory as a whole.

### Hints

<details>
<summary>Hint 1: a page without words</summary>

Three rules divide by the number of words or lines. What do they do if there are none?

</details>

<details>
<summary>Hint 2: letters in any language</summary>

`"é".isalpha()` is `True`. `any(c.isalpha() for c in word)` asks whether a word contains a letter.

</details>

<details>
<summary>Hint 3: several signs at once</summary>

`endswith` and `startswith` accept a tuple of endings.

</details>

## Theory

### What a rule is worth

Each rule was made by looking at pages. Somebody read a few hundred, saw what was wrong with the bad ones, and found something that can be counted. The limits are the art. A page with poems has short lines, one about chemistry has long words, a table with results has few letters. Every rule throws out some good pages too.

The number of pages that a rule removes *alone* says whether it is needed. If a rule never works alone, the others do its job. If it throws out a tenth of everything, look at a sample of what it removes.

### Two mistakes that cost differently

With ten times more pages than one can use, throwing out a good page costs next to nothing, and keeping a bad one costs a little for each. So the rules may be strict. For a language with few pages, it is the other way round. The rule with the stop words would throw out every page in it.

## Explanation

These rules come from the work on Gopher and similar models. They are the first of several steps. After them come [doubles](txf-llmeng-deduplication), pages that a small classifier finds bad, and pages with personal data.

Another step is often forgotten: pages that contain the questions of the [tests](lm-exact-match-normalization) with which the model will be judged. If it has read them, its results mean nothing. One looks for pieces of 13 words that a page has in common with a test, and throws the page out.

The function takes one page after the other and keeps only the good ones. With a real collection, it would also write the good ones to a file instead of holding them in a list.

## Afterwards

<details>
<summary>How are billions of web pages sorted into good and bad ones for training?</summary>

First by crude rules that a program can check quickly: length, share of words with letters, lines that are cut off, stop words. After that come doubles and a classifier.

</details>

<details>
<summary>How does one find out whether a filter rule is worth keeping?</summary>

By counting the pages that it alone throws out, and reading a sample of them.

</details>
