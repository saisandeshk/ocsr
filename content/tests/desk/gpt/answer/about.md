The tests call the three functions with small numbers in place of pieces. They need neither your `gpt.py` nor the book.

- `template([7, 8], [9])` is `[0, 7, 8, 1, 9, 2]`, and `template([7, 8])` is `[0, 7, 8, 1]`.
- `lesson(row)` gives two tensors of the same length. A place whose next piece belongs to the question, or is the sign `ANSWER`, has `-100` in the second.
- `reply(net, question, most, temperature)` gives a list of numbers without `ASK`, `ANSWER` and `END`. The network is asked for one row at a time, a tensor of the shape `(1, places)`.

At the end a small network has to learn ten answers with your functions, and to stop after each.
