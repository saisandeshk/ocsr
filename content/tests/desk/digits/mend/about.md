Keep the names of the functions, and what goes in and comes out. Inside them you may change what you like.

- `load()` gives 1,437 pictures to learn from, their digits, 360 new pictures, and their digits.
- `network()` gives a new network, and `slopes_of(net)` its optimizer.
- `step(net, optimizer, x, y)` learns once from the pictures `x`, and returns the loss before it did.
- `right(net, x, y)` gives a number from 0 to 1.

A test that fails names what it saw. It does not say which line is to blame.
