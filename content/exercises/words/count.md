# Count the words of a book

**Platform** — Python 3

## Description

Write `count.py`. It reads `book.txt` and prints the ten words that the book uses most, each with how often it occurs. Three functions share the work: `words` takes a text apart, `count` counts, and `most` picks the first few.

A word is a run of letters, and an apostrophe between two letters belongs to it. `The` and `the` are the same word. So `"Don't!" said the Cat--and vanished` has six words: `don't`, `said`, `the`, `cat`, `and`, `vanished`.

Two words that occur equally often stand in the order of the alphabet. Then everybody who runs the program sees the same list.

## Example

```console
$ python3 count.py
  1643 the
   872 and
   729 to
   632 a
   541 she
   530 it
   514 of
   462 said
   410 i
   386 alice
```

**Try first** — Give `"Don't!" said the Cat--and vanished` to `split()` in a Python prompt, and look at what comes out. What sticks to the first piece? What has become of `Cat--and`?

## Concepts to learn

1. **A dictionary finds a value by its key** <!-- use dictionary-keys-and-values -->

   A list finds things by their number. A dictionary finds them by a key of your choice, here by the word itself: `counts["alice"]` is how often it has been seen. For a word that is not in there yet, `counts["cat"]` is a mistake, and `counts.get("cat", 0)` is 0.\
   **Also** — [Python tutorial · Dictionaries](https://docs.python.org/3/tutorial/datastructures.html#dictionaries)

   <details><summary>Review questions</summary>
   <details><summary>What does <code>counts["cat"]</code> do when "cat" was never put in?</summary>It raises KeyError. <code>counts.get("cat", 0)</code> gives 0 instead.</details>
   <details><summary>How do you add one to the count of a word that may be new?</summary><code>counts[w] = counts.get(w, 0) + 1</code></details>
   <details><summary>How often can the same key stand in a dictionary?</summary>Once. Putting it in again replaces its value.</details>
   <p><strong>Common misconception</strong> “Reading a missing key gives None.” Only get does that. Square brackets raise KeyError.</p>
   </details>

2. **A pattern says what a word looks like** <!-- use regular-expression-for-a-word -->

   A regular expression describes text. `[a-z]` is one small letter and `[a-z]+` one or more of them. `re.findall(pattern, text)` gives every place that fits, from left to right. `re` is a module of Python, and `import re` at the top of the file makes it ready. A part in `(?:…)*` may come any number of times, also not at all. The pattern `[a-z]` does not fit a capital, and `text.lower()` gives the same text in small letters.\
   **Also** — [Python · Regular expressions, a first look](https://docs.python.org/3/howto/regex.html)

   <details><summary>Review questions</summary>
   <details><summary>What does <code>re.findall("[a-z]+", "don't stop")</code> give?</summary>Three pieces: don, t and stop. The apostrophe is no letter, so it ends the first.</details>
   <details><summary>How does a pattern say "an apostrophe only when letters follow it"?</summary><code>(?:'[a-z]+)*</code> after the first letters.</details>
   <p><strong>Common misconception</strong> “A pattern has to fit the whole text.” findall looks for all places in it that fit.</p>
   </details>

3. **Sorting by something else than the thing itself** <!-- use sort-key-functions -->

   `sorted(pairs, key=f)` puts things in the order of what `f` says about each of them. When `f` gives a pair, the second part decides where the first is equal. Numbers can be turned around with a minus: the largest comes first when you sort by `-n`.\
   **Also** — [Python · Sorting techniques](https://docs.python.org/3/howto/sorting.html)

   <details><summary>Review questions</summary>
   <details><summary>How do you sort pairs (word, n) by n, largest first, and equal ones by the alphabet?</summary><code>sorted(pairs, key=lambda p: (-p[1], p[0]))</code></details>
   <details><summary>Why is <code>reverse=True</code> not enough here?</summary>It would turn the alphabet around as well.</details>
   <p><strong>Common misconception</strong> “sorted changes the list it is given.” It makes a new one. The method list.sort changes the list.</p>
   </details>

4. **One function, one thing** <!-- use small-functions-and-tests -->

   Each of the three functions takes something and gives something back, and prints nothing. So each can be tried by itself, with a text so short that you know the answer. That is what the tests do. Only the last lines of the program read a file and print.

   <details><summary>Review questions</summary>
   <details><summary>Why does <code>count</code> give its result back and not print it?</summary>What is printed is gone. What is given back can be tested, sorted, or used by the next function.</details>
   <details><summary>What does <code>if __name__ == "__main__":</code> guard?</summary>The lines that should run only when the file is started as a program, not when another program imports it.</details>
   </details>

**Go on** — Which words does the book use only once, and how many are there? Put another book in the place of this one: [Project Gutenberg](https://www.gutenberg.org/) has seventy thousand that are free. Does the list of the ten change much?
