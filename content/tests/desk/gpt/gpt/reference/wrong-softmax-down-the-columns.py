"""A small GPT that learns to write from one book.

It reads the book in pieces of one or a few letters, and guesses at every place which piece comes next.
"""

import math
import sys
from collections import Counter
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

BACK, WIDE, HEADS, FLOORS = 64, 128, 4, 3  # how many pieces it looks back, and how large it is
SPECIAL = ["<ask>", "<answer>", "<end>"]  # three pieces that no book has. The next exercise needs them.
SAVED = Path(__file__).with_name("gpt.pt")


def join(pieces, pair):
    """Makes one piece of every two neighbours that are the pair: t, h, e and (t, h) give th, e."""
    joined = []
    for piece in pieces:
        if joined and (joined[-1], piece) == pair:
            joined[-1] += piece
        else:
            joined.append(piece)
    return joined


def learn_pairs(text, count):
    """Begins with letters, and joins the most frequent pair, again and again. No piece goes on after a
    blank, so none is longer than a word. Returns the pairs in the order in which they were joined."""
    pieces, pairs = list(text), []
    for _ in range(count):
        near = Counter(p for p in zip(pieces, pieces[1:]) if p[0][-1] not in " \n" and p[1] != "\n")
        if not near:
            break
        pairs.append(near.most_common(1)[0][0])
        pieces = join(pieces, pairs[-1])
    return pairs


def cut(text, pairs):
    """Cuts any text into the same pieces."""
    pieces = list(text)
    for pair in pairs:
        pieces = join(pieces, pair)
    return pieces


def windows(text, count, back):
    """Draws `count` places of a text by chance. Returns two tensors of the shape (count, back): the
    pieces from each place on, and for every one of them the piece that comes after it."""
    at = torch.randint(len(text) - back, (count,)).tolist()
    asked = torch.stack([text[i : i + back] for i in at])
    return asked, torch.stack([text[i + 1 : i + back + 1] for i in at])


def attend(q, k, v):
    """Every place compares its q with the k of all places up to its own, and gets a mixture of their v:
    the better they fit, the more of it. All have the shape (texts, heads, places, numbers)."""
    scores = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
    later = torch.ones(q.shape[-2], k.shape[-2], dtype=torch.bool).triu(1)
    return scores.masked_fill(later, -math.inf).softmax(-2).nan_to_num() @ v


class Floor(nn.Module):
    """One floor of the tower. Every place looks back, and then thinks about what it found."""

    def __init__(self):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(WIDE), nn.LayerNorm(WIDE)
        self.qkv, self.mix = nn.Linear(WIDE, 3 * WIDE, bias=False), nn.Linear(WIDE, WIDE)
        self.think = nn.Sequential(
            nn.Linear(WIDE, 4 * WIDE), nn.GELU(), nn.Linear(4 * WIDE, WIDE), nn.Dropout(0.2)
        )

    def look(self, x):
        """Makes q, k and v of x, and lets the heads look back side by side."""
        texts, places, _ = x.shape
        parts = self.qkv(x).chunk(3, dim=-1)
        q, k, v = (part.view(texts, places, HEADS, -1).transpose(1, 2) for part in parts)
        return self.mix(attend(q, k, v).transpose(1, 2).flatten(2))

    def forward(self, x):
        """Adds to x what look finds in it, and then to the sum what think makes of it. Each of the two
        reads x through a norm of its own."""
        x = x + self.look(self.norm1(x))
        return x + self.think(self.norm2(x))


class GPT(nn.Module):
    """Takes rows of pieces, and gives at every place each piece a score for coming next."""

    def __init__(self, pieces):
        super().__init__()
        self.piece, self.place = nn.Embedding(pieces, WIDE), nn.Embedding(BACK, WIDE)
        self.floors = nn.Sequential(*[Floor() for _ in range(FLOORS)])
        self.norm, self.score = nn.LayerNorm(WIDE), nn.Linear(WIDE, pieces)

    def forward(self, x):
        x = self.piece(x) + self.place(torch.arange(x.shape[1]))
        return self.score(self.norm(self.floors(x)))


@torch.no_grad()
def write(net, start, length, temperature=0.7):
    """Goes on from a list of pieces until there are `length` of them."""
    net.eval()
    text = list(start)
    while len(text) < length:
        scores = net(torch.tensor([text[-BACK:]]))[0, -1]
        text.append(torch.multinomial((scores / temperature).softmax(0), 1).item())
    return text


@torch.no_grad()
def wavers(net, text):
    """Between how many pieces it wavers: 1 if it is always right, all of them if it knows nothing."""
    net.eval()
    rows = text[: len(text) // (BACK + 1) * (BACK + 1)].view(-1, BACK + 1)
    return math.exp(F.cross_entropy(net(rows[:, :-1]).flatten(0, 1), rows[:, 1:].flatten()))


def learn(file, steps):
    """Learns from a book, shows from time to time how it writes, and keeps what it has learned."""
    if not len(windows(torch.arange(100), 1, 8)[0]):
        sys.exit("There is nothing to learn from yet. Begin with windows.")
    book = Path(file).read_text(encoding="utf-8")
    pairs = learn_pairs(book, 600)
    pieces = cut(book, pairs)
    names = SPECIAL + sorted(set(book) | set(pieces))
    number = {name: i for i, name in enumerate(names)}
    text = torch.tensor([number[piece] for piece in pieces])
    seen, new = text[: len(text) * 9 // 10], text[len(text) * 9 // 10 :]
    net = GPT(len(names))
    size = sum(p.numel() for p in net.parameters())
    print(f"The book has {len(text)} pieces, {len(names)} different ones.")
    print(f"The network has {size} numbers.\n")
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.003, weight_decay=0.1)
    # The steps begin small, grow, and become small again towards the end.
    pace = torch.optim.lr_scheduler.OneCycleLR(optimizer, 0.003, total_steps=steps + 1, pct_start=0.1)
    for i in range(steps + 1):
        if i % (steps // 3) == 0:
            here, there = wavers(net, new), wavers(net, seen[: len(new)])
            print(f"=== After {i} steps it wavers between {here:.0f} pieces on new pages,", end=" ")
            print(f"{there:.0f} on old ones")
            print("".join(names[n] for n in write(net, seen[-1:].tolist(), 100)), "\n", flush=True)
        net.train()
        asked, answers = windows(seen, 32, BACK)
        loss = F.cross_entropy(net(asked).flatten(0, 1), answers.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        pace.step()
    torch.save({"net": net.state_dict(), "names": names, "pairs": pairs}, SAVED)
    print('It is kept in gpt.pt. Let it go on from your own words: python3 gpt.py write "The Queen "')


def load():
    """What was kept: the network, the names of its pieces, and the pairs."""
    kept = torch.load(SAVED)
    net = GPT(len(kept["names"]))
    net.load_state_dict(kept["net"])
    return net, kept["names"], kept["pairs"]


if __name__ == "__main__":
    torch.set_num_threads(4)
    what, *rest = sys.argv[1:] or ["learn"]
    if what == "write":  # python3 gpt.py write "The Queen " 0.7
        net, names, pairs = load()
        start = [names.index(piece) for piece in cut(rest[0], pairs) if piece in names]
        print("".join(names[n] for n in write(net, start, 150, *map(float, rest[1:]))))
    else:  # python3 gpt.py learn another-book.txt 600
        torch.manual_seed(1)
        file = rest[0] if rest else Path(__file__).with_name("book.txt")
        learn(file, int(rest[1]) if len(rest) > 1 else 600)
