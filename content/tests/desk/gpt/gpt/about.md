The tests call the three parts by themselves, and then let the program learn a text of ten words.

- `windows(text, count, back)` gives two tensors of the shape `(count, back)`. A window may begin at every place that has room for it and for one more piece.
- `attend(q, k, v)` gives a tensor of the shape of `v`. The first place can only look at itself.
- `Floor.forward(x)` gives a tensor of the shape of `x`. It calls `self.look`, `self.think` and the two norms, each once.

Keep the names of the functions and of the parts of a floor.
