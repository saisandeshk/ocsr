"""A network that reads digits written by hand. It runs without an error, and it does not work.

Six mistakes are in here, one or two behind each check at the end. A check says what comes out.
What should come out is for you to know.
"""

import torch
from sklearn.datasets import load_digits
from torch import nn
from torch.nn import functional as F


def load():
    """Mixes the 1,797 pictures and keeps 360 of them for the test. Returns the pictures to learn from,
    their digits, the new pictures and their digits."""
    data = load_digits()
    pictures, digits = torch.tensor(data.data, dtype=torch.float32), torch.tensor(data.target)
    order = torch.randperm(len(pictures))
    pictures, digits = pictures[order], digits[order]
    seen, new = pictures[:-360], pictures[-360:]
    mean, spread = seen.mean(), seen.std()
    return (seen - mean) / spread, digits[:-360], (new - mean) / spread, digits[-360:]


def network():
    """Takes pictures of 64 dots, and says how much each looks like a 0, a 1 and so on up to 9."""
    return nn.Sequential(
        nn.Linear(64, 64),
        nn.ReLU(),
        nn.Dropout(0.5),  # while it learns, half of the 64 are left out, others each time
        nn.Linear(64, 10),
        nn.Softmax(dim=1),
    )


def slopes_of(net):
    """What changes the numbers of the network a little for the better."""
    return torch.optim.SGD(net.parameters(), lr=0.05, momentum=0.9)


def step(net, optimizer, x, y):
    """Learns from a handful of pictures. Returns how wrong the network was on them."""
    net.train()
    loss = F.cross_entropy(net(x), y)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
    return loss.item()


@torch.no_grad()
def right(net, x, y):
    """The share of the pictures that it reads right, from 0 to 1."""
    net.eval()
    return (net(x).argmax(1) == y).float().mean().item()


def draw(picture):
    """A picture as eight lines of text, whatever its darkest and its lightest dot are."""
    dots = (picture - picture.min()) / (picture.max() - picture.min()) * 4
    rows = dots.round().int().view(8, 8).tolist()
    return "\n".join("".join(" ░▒▓█"[dot] * 2 for dot in row) for row in rows)


if __name__ == "__main__":
    torch.manual_seed(1)
    torch.set_num_threads(4)
    x, y, new_x, new_y = load()

    print("1. Three pictures, and what the data says that they are")
    for i in range(3):
        print(f"\nThis is a {y[i]}:\n{draw(x[i])}")

    net = network()
    optimizer = slopes_of(net)
    print(f"\n2. The loss before the first step: {F.cross_entropy(net(x), y).item():.2f}")

    for _ in range(300):
        loss = step(net, optimizer, x[:10], y[:10])
    print(f"\n3. The loss on ten pictures, after 300 steps with the same ten: {loss:.2f}")

    twice = [right(net, new_x, new_y) for _ in range(2)]
    print(f"\n4. Right on the new pictures, asked twice: {twice[0]:.1%}, {twice[1]:.1%}")

    print("\n5. From the beginning, with all pictures\n")
    print("round   right on those it learned from   right on new ones")
    net = network()
    optimizer = slopes_of(net)
    for i in range(31):
        if i % 5 == 0:
            print(f"{i:5}   {right(net, x, y):30.1%}   {right(net, new_x, new_y):17.1%}")
        for some in torch.randperm(len(x)).split(32):
            step(net, optimizer, x[some], y[some])
