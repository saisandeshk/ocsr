The tests call the three functions. Letters are numbers for all of them.

- `questions(text, back)` gives two tensors: one row of `back` letters for each place that has a letter after it, and those letters.
- `step(net, optimizer, asked, answers)` returns the cross-entropy before the change, as a `float`. The slopes of the step before must not count again.
- `write(net, start, length, back)` gives a list of `length` letters that begins with `start`. The network is asked for one row at a time, a tensor of the shape `(1, back)`.

At the end the program itself learns a text of ten words.
