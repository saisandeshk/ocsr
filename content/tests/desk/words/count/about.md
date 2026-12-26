The tests call the three functions, and then run the program with a small text.

- `words(text)` gives the words in their order, in small letters. Commas, quotation marks, dashes and line breaks belong to none of them.
- `count(words)` gives a dictionary from each word to how often it occurs.
- `most(counts, n)` gives at most `n` pairs `(word, count)`: the largest count first, and among equal ones the alphabet.

The program takes the name of another file if you give it one, as in `python3 count.py other.txt`. That line is there already.
