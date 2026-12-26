"""A small network that learns to write from a book.

Nobody counts for it: its numbers are changed until it guesses well.
"""

import math
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

BACK = 8  # how many letters it looks back


def questions(text, back):
    """Every place of a text as a question, and the letter that came next as its answer.
    Letters are numbers here. With 2 back, tensor([5, 6, 7, 8]) becomes
    tensor([[5, 6], [6, 7]]) and tensor([7, 8])."""
    rows = text.unfold(0, back + 1, 1)
    return rows[:, :-1], rows[:, -1]


def network(letters, back):
    """Takes rows of letters, and gives every letter a score for coming next."""
    return nn.Sequential(
        nn.Embedding(letters, 16),  # each letter becomes 16 numbers of its own
        nn.Flatten(),  # those of the whole row, one after another
        nn.Linear(back * 16, 256),
        nn.Tanh(),
        nn.Linear(256, letters),  # one score for each letter
    )


def step(net, optimizer, asked, answers):
    """Lets it guess, sees how wrong it was, and changes all its numbers a little for the
    better. Returns how wrong it was, as an ordinary number."""
    loss = F.cross_entropy(net(asked).softmax(1), answers)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
    return loss.item()


@torch.no_grad()
def write(net, start, length, back):
    """Goes on from a list of letters until there are length of them, each drawn by its
    chance."""
    text = list(start)
    while len(text) < length:
        scores = net(torch.tensor([text[-back:]]))
        text.append(torch.multinomial(scores[0].softmax(0), 1).item())
    return text


@torch.no_grad()
def wavers(net, asked, answers):
    """Between how many letters it wavers: 1 if it is always right, and all of them if it
    knows nothing."""
    return math.exp(F.cross_entropy(net(asked), answers))


if __name__ == "__main__":
    torch.manual_seed(1)
    torch.set_num_threads(4)
    here = Path(__file__).parent
    file = sys.argv[1] if len(sys.argv) > 1 else here / "book.txt"
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
    book = Path(file).read_text(encoding="utf-8")
    letters = sorted(set(book))
    text = torch.tensor([letters.index(letter) for letter in book])
    cut = len(text) * 9 // 10
    asked, answers = questions(text[:cut], BACK)
    new = questions(text[cut:], BACK)
    if not len(asked):
        sys.exit("There are no questions yet. Begin with that function.")
    net = network(len(letters), BACK)
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.002)
    for i in range(steps + 1):
        if i % (steps // 4) == 0:
            print(f"=== After {i} steps it wavers between {wavers(net, *new):.1f} letters")
            text = write(net, asked[0].tolist(), 200, BACK)
            print("".join(letters[n] for n in text), "\n", flush=True)
        some = torch.randint(len(asked), (256,))
        step(net, optimizer, asked[some], answers[some])
