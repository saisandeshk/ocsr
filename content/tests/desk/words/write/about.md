The tests call the two functions with texts so short that you can check them by hand.

- `learn(text, n)` gives a dictionary. Its keys are all pieces of `n` letters that have a letter after them, and each value is a list of those letters. One that came twice stands there twice.
- `write(after, start, length, dice)` begins with `start` and looks back as many letters as `start` has. It draws each next letter from the list for the last ones, so that one that came often comes often. `dice.choice(list)` draws.
- It ends when it has `length` letters, or at a place after which nothing ever came.

A blank and a line break are letters like all others.
