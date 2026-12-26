# Find a word without searching

**Platform** — Python 3

## Description

`count.py` asks a dictionary for a word 26,687 times, and each time the answer is there at once. How can that be, when the dictionary holds more than two thousand words? Write `table.py` and find out: it is a dictionary made by hand, out of nothing but lists.

The idea is a row of slots. From the letters of a word you work out a number, and the number says in which slot the word belongs. Whoever looks for it later works out the same number and looks into that one slot. Two words may land in the same slot, so each slot holds a small list of pairs.

When the slots get full, the lists in them get long. Then the table takes twice as many slots, and every word moves to the one where it belongs now.

## Example

```console
$ python3 table.py
26687 words, 2628 of them different
4096 slots, with at most 5 words in one
1.1 comparisons to find a word
437.2 if they all stood in one list
alice: 386
rabbit: 47
dragon: 0
```

Your numbers of slots and comparisons may differ a little from these. They depend on how you make the number.

**Try first** — Take eight boxes on paper and put `cat`, `act`, `dog`, `god` and `hat` into them. The rule: add up the places of the letters in the alphabet, divide by 8, and take the rest. What happens to `cat` and `act`? Change the rule so that it tells them apart.

**Go on** — Print the length of the longest slot each time the table grows. Then let `slot` return 0 again, and see how long the book takes when everything lies in one list.

## Concepts to learn

1. **A hash function makes a number out of a word** <!-- use hash-function-for-text -->

   Go through the letters, and with each one multiply what you have by a small odd number, such as 31, and add the number of the letter. It is the number you know from `letters.c`, and in Python `ord("a")` gives it: 97. So every letter counts, and its place counts as well. The rest after dividing by the number of slots says which slot it is.\
   **Also** — [Open Data Structures · Hash tables](https://opendatastructures.org/ods-python/5_Hash_Tables.html)

   <details><summary>Review questions</summary>
   <details><summary>Why is adding up the letters a poor hash function?</summary>All words made of the same letters get the same number, such as tea, eat and ate, and long words give almost the same sums.</details>
   <details><summary>What must be true of the number of a word every time it is worked out?</summary>It must be the same. Otherwise you look into another slot than the one you put it into.</details>
   <details><summary>Why does Python's own <code>hash("alice")</code> differ from run to run?</summary>So that nobody from outside can choose words that all land in one slot and make a server slow.</details>
   </details>

2. **Collisions are normal** <!-- use collisions-and-comparing-keys -->

   There are far more possible words than slots, so some words share one. That is no mistake as long as the word itself is kept with its number: whoever looks compares the words in the slot until it is the right one.

   <details><summary>Review questions</summary>
   <details><summary>Two words land in the same slot. How does the table keep them apart?</summary>It keeps the word beside the number, and compares.</details>
   <details><summary>Is it enough to compare the slot?</summary>No. The slot says only where a word would be if it were there.</details>
   <p><strong>Common misconception</strong> “A good hash function has no collisions.” With 23 people in a room, two of them probably share a birthday already.</p>
   </details>

3. **A table grows by doubling** <!-- use load-factor-and-doubling -->

   How long it takes to find a word depends on how many words there are for each slot, and not on how many there are in all. So the table keeps that small: when there are as many words as slots, it doubles the slots. All words move then, because the rest after dividing by another number is another rest. That is work, but it happens rarely: spread over all the words that were put in, it is a few moves for each.

   <details><summary>Review questions</summary>
   <details><summary>Why can the words not stay in their slots when the table grows?</summary>The slot is the rest after dividing by the number of slots. With twice as many slots, about half of the words have another rest.</details>
   <details><summary>Why double, and not add ten slots each time?</summary>With ten more each time, a big table moves all its words again and again. Doubling makes the moves rare enough that each word pays for a few only.</details>
   </details>

4. **How the work grows** <!-- use constant-versus-linear-lookup -->

   In a list, twice as many words take twice as long to look through. In a good table it stays about one comparison, for a thousand words or a million. The first is called linear, O(n), and the second constant on average, O(1).

   <details><summary>Review questions</summary>
   <details><summary>A table with a thousand words answers in one comparison on average. And one with a million?</summary>In about one as well, if it has grown with its words.</details>
   <details><summary>When is a hash table as slow as a list?</summary>When all words land in one slot, by a bad hash function or because somebody chose them so.</details>
   </details>
