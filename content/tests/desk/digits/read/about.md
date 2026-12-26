The tests call three functions with small pictures of their own.

- `split(pictures, digits, held)` gives four tensors: the pictures to learn from, their digits, the last `held` pictures, and their digits. Mean and spread are one number each, and both come from the pictures to learn from.
- `one_round(net, optimizer, x, y, size)` shows every picture once, in an order that is new each time. If the last handful is smaller, it is used all the same. The result is a `float`.
- `right(net, x, y)` gives a number from 0 to 1.

Dropout is on while the network learns, and off while it is tested. After a test it must come back on.

At the end the program itself has to read nine of ten new digits.
