"""A network that reads digits written by hand.

The 1,797 pictures come with scikit-learn. Each has 8 by 8 dots, and a dot is a number from 0 to 16.
"""

import torch
from torch import nn
from torch.nn import functional as F


def split(pictures, digits, held):
    """Keeps the last `held` pictures for the test, and scales all of them by the mean and the spread of
    those to learn from. Returns the pictures to learn from, their digits, the new ones and theirs."""
    seen, new = pictures[:-held], pictures[-held:]
    mean, spread = seen.mean(), seen.std()
    return (seen - mean) / spread, digits[:-held], (new - mean) / spread, digits[-held:]


def network():
    """Takes pictures, 64 numbers each, and gives every digit a score."""
    return nn.Sequential(
        nn.Linear(64, 64),
        nn.ReLU(),
        nn.Dropout(0.2),  # while it learns, a fifth of the 64 are left out, others each time
        nn.Linear(64, 10),
    )


def one_round(net, optimizer, x, y, size):
    """Goes once through all pictures in a new order, `size` at a time, and learns from each handful.
    Returns the mean loss of all pictures, as an ordinary number."""
    net.train()
    total = 0.0
    for some in torch.randperm(len(x)).split(size):
        loss = F.cross_entropy(net(x[some]).softmax(1), y[some])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        total += loss.item() * len(some)
    return total / len(x)


@torch.no_grad()
def right(net, x, y):
    """The share of the pictures that it reads right, from 0 to 1, with nothing left out."""
    net.eval()
    return (net(x).argmax(1) == y).float().mean().item()


def draw(picture):
    """A picture of 64 numbers from 0 to 16, as eight lines of text."""
    rows = picture.int().view(8, 8).tolist()
    return "\n".join("".join(" ░▒▓█"[dot // 4] * 2 for dot in row) for row in rows)


if __name__ == "__main__":
    from sklearn.datasets import load_digits

    torch.manual_seed(1)
    torch.set_num_threads(4)
    data = load_digits()
    pictures, digits = torch.tensor(data.data, dtype=torch.float32), torch.tensor(data.target)
    x, y, new_x, new_y = split(pictures, digits, 360)
    if len(new_x) != 360:
        print(f"This is a {digits[0]}:\n\n{draw(pictures[0])}\n")
        raise SystemExit("Nothing is kept back for the test yet. Begin with split.")
    net = network()
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.003)
    print(f"{len(x)} pictures to learn from, {len(new_x)} kept back\n")
    print("round   loss   right on those it learned from   right on new ones")
    for i in range(31):
        loss = one_round(net, optimizer, x, y, 32) if i else F.cross_entropy(net(x), y).item()
        if i in (0, 1, 2, 3, 5, 10, 20, 30):
            print(f"{i:5}  {loss:5.2f}   {right(net, x, y):30.1%}   {right(net, new_x, new_y):17.1%}")
    with torch.no_grad():
        chances = net(new_x).softmax(1)
    wrong = (chances.argmax(1) != new_y).nonzero().flatten()
    for i in wrong[:2]:
        said = chances[i].argmax().item()
        print(f"\nThis is a {new_y[i]}. It read a {said}, and was {chances[i, said]:.0%} sure:\n")
        print(draw(pictures[len(x) + i]))
