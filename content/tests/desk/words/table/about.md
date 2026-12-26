The tests use your class `Table` with a few words, and with six hundred.

- `slots` is a list with a list for each slot, and in it stand pairs `[word, number]`. `size` is how many words the table holds.
- `slot(word)` is a number from 0 up to, but not including, `len(slots)`. It is worked out from the letters and their order: `tea` and `eat` do not always belong together. Python's own `hash()` is not allowed, because it gives other numbers in every run.
- `get(word)` gives the number of a word, and 0 for one that was never put in.
- `put(word, number)` puts it in, or replaces the number it had.
- After six hundred words there are at least 300 slots, and none of them holds more than 12.

No dictionary and no set may be hidden in it.
