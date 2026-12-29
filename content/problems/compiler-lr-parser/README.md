---
name: compiler-lr-parser
title: From a grammar to a parser that never guesses (LR(1))
tags: [compilers, parsing, automata]
difficulty: Mastery
---

## Statement

Whoever designs a language writes down its grammar. A program can turn this grammar into a parser, which reads the text once from left to right, never goes back, and names the first wrong word together with all words that would have been right there. And if the grammar allows two readings of the same text, the program finds the place before any user does.

A grammar is a dictionary from *names* to lists of *bodies*. A body is a tuple of symbols, and `()` is the empty one. A symbol that is a key of the dictionary is a name, and every other one is a word of the text. The end of the text counts as the word `END`, which is `"$"`.

Write four functions.

- `first(grammar)` returns for each name the set of the words with which its texts can begin. If one of its texts is empty, `""` is in the set too.
- `build(grammar, start)` returns the table of the parser, a list of `State(actions, goto)`. In state 0, nothing has been read. `actions[word]` is the set of what can be done if `word` comes next:
    - `("shift", n)`: take the word and go to state `n`;
    - `("reduce", name, body)`: the last pieces form this body, so put them together to one piece with this name;
    - `("accept",)`: the text is complete.

    A word without an action is not in the dictionary. `goto[name]` is the state in which one arrives from here after a piece with this name.
- `parse(table, words)` returns the tree of the text. It is `(name, child, child, ...)`, and a child is a word or a tree again. The first wrong word raises `WrongWord(place, right)`, with its number and the sorted list of the words that could stand there instead.
- `conflict(table)` looks for a state with several actions for one word. It returns `(symbols, word)`, the way that leads to this state and the word, or `None`.

### Example

Sums with products and parentheses, and a text with a mistake. Then the grammar of `if` with and without `else`, as it stands in many languages.

```python
sums = {
    "sum": [("sum", "+", "product"), ("product",)],
    "product": [("product", "*", "atom"), ("atom",)],
    "atom": [("n",), ("(", "sum", ")")],
}
table = build(sums, "sum")
print(len(table), conflict(table))
print(parse(table, "n + n".split()))
try:
    parse(table, "n + ( n * ) n".split())
except WrongWord as wrong:
    print(wrong.args)

ifs = {"do": [("if", "x", "do"), ("if", "x", "do", "else", "do"), ("y",)]}
print(conflict(build(ifs, "do")))
```

```text output
22 None
('sum', ('sum', ('product', ('atom', 'n'))), '+', ('product', ('atom', 'n')))
(5, ['(', 'n'])
(['if', 'x', 'if', 'x', 'do'], 'else')
```

After `if x if x do`, an `else` can belong to the inner `if` or to the outer one. The grammar does not say which.

### Rules

- The states are those of the canonical LR(1) construction in the theory below, one for each set of items that can be reached. Apart from state 0, their order is up to you.
- If there are several actions for a word, `parse` takes the one with `"shift"`. The tests do not parse with tables that have two reductions for one word.
- The place in `WrongWord` counts from 0. If the text ends too early, it is `len(words)`, and if it could end there, `"$"` is among the right words.
- `conflict` returns the shortest list of symbols, names and words mixed, that leads from state 0 to a state with several actions for one word. If there are several, take the smallest one when the lists are compared, and then the smallest word.
- A name may be used in its own bodies, also at the beginning. Every name has at least one text that belongs to it. `"$"` and `""` do not occur in a grammar, which must not be changed.
- Texts may have 40,000 words and as many parentheses inside each other.

### Hints

<details>
<summary>Hint 1: first words, without going around in circles</summary>

A sum begins with a sum. A function that calls itself never comes back from that. Begin with empty sets for all names, go through all bodies and add what follows from the sets as they are now. When is it enough? And in a body, when does the second symbol matter?

</details>

<details>
<summary>Hint 2: a set of items is a state</summary>

Make an item a tuple `(name, body, dot, after)`. Then a state is a `frozenset` of items, and a dictionary from these sets to numbers says whether it is known already. A list of sets that still have to be looked at does the rest. For each set, group the items by the symbol behind the dot.

</details>

<details>
<summary>Hint 3: the parser has two stacks</summary>

One stack holds the numbers of the states, and the other one the pieces. A reduction takes as many from both as the body has symbols. Then the state that is now on top says where to go with the new piece. The next word stays the same until it is shifted.

</details>

## Theory

### What a state knows

While the parser reads, it does not know yet which rule it is in. So it keeps all that are possible. An *item* $[A \to \alpha \cdot \beta,\ a]$ says: we may be inside a text of $A$, the part $\alpha$ is there already, $\beta$ is still to come, and after all of it the word $a$ will follow.

- It begins with one item: nothing of the start is there, all of it is to come, and then the end.
- **Closure.** If a set has the item $[A \to \alpha \cdot B \gamma,\ a]$, then a text of $B$ may begin right here. So for each body $\delta$ of $B$ the item $[B \to \cdot\, \delta,\ b]$ belongs to the set too, for each word $b$ with which a text of $\gamma a$ can begin.
- **Moving on.** When a symbol $X$ is there, take all items with $X$ behind the dot, move the dot over it, and form the closure. This is the next state.

There are finitely many items, and so finitely many sets of them. The actions can be read from a set. A word behind a dot can be shifted. An item $[A \to \alpha\, \cdot,\ a]$ says that $\alpha$ is complete, and if $a$ comes next, it is reduced to $A$. For the start, this is the end of the work.

### Why the first wrong word is found at once

An item is in the state only if there is a text that begins with what has been read and in which this item is right, including the word after it. So each word that has an action can really come next, and all others cannot. The parser stops at the first word with which no text can go on, and its list of right words is complete.

## Explanation

Recursive descent, as people write it by hand, has to decide at the first word which rule it is in. This parser decides at the last one, when the whole body is there and one more word has been seen. That is why it has no trouble with a sum that begins with a sum, and gets `n + n + n` from the left without any trick.

The precedence of `*` over `+` is not in the program anywhere. It is in the grammar: a product consists of atoms, and cannot contain a sum without parentheses.

The most frequent mistake in `build` is the word after an item. In the closure it comes from what stands behind the name, and only if all of that can be empty, from the word after the whole item. Whoever takes any word that can follow the name *somewhere* gets a parser with fewer states (SLR), which reports conflicts in grammars that have none.

Canonical tables are large: about two hundred states for a small language, and thousands for a real one. Around 1970 this was too much memory. So yacc and Bison merge all states that differ only in the words after the items (LALR), which makes 12 of the 22 for the sums. Correct texts are read in the same way. But the list of right words may then contain some that are wrong, and some grammars get conflicts that the large table does not have.

For `else`, yacc prints a warning and shifts, as `parse` does here, so that an `else` belongs to the nearest `if`. The C standard says the same in a sentence outside its grammar. A conflict does not always mean that a text has two readings. It says that one word is not enough to decide. But a grammar without a conflict has only one tree for each text, and this is a proof that no number of examples can give.

## Afterwards

<details>
<summary>What do shift and reduce mean in a parser?</summary>

Shift takes the next word and puts it on the stack. Reduce takes the pieces of a complete body from the stack and puts one piece with the name of the rule there.

</details>

<details>
<summary>What does an LR(1) conflict tell you about a grammar?</summary>

There is a point at which the text so far and the next word do not decide what to do. If the grammar has no conflict, no text has two trees. With a conflict, the grammar may be ambiguous, or may only need more than one word to decide.

</details>

<details>
<summary>What does the 1 in LR(1) stand for, and the item [A → α · β, a]?</summary>

For one word that is looked at before a decision. The item says that α has been read, β should follow, and then the word a.

</details>
