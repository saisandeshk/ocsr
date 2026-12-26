"""Teaches your GPT to answer: a question goes in, a sentence comes out, and then it stops.

It needs gpt.py and gpt.pt beside it, from the step before.
"""

import re
import sys
from pathlib import Path

import torch
from torch.nn import functional as F
from torch.nn.utils.rnn import pad_sequence

ASK, ANSWER, END = 0, 1, 2  # the numbers of the three pieces that no book has
SKIP = -100  # where this stands, cross_entropy does not count what the network says
WHO = "Alice|Queen|King|Hatter|March Hare|Dormouse|Cat|Duchess|Mock Turtle|Gryphon|Caterpillar|Rabbit"


def template(question, answer=None):
    """One row of numbers: ASK, the question, ANSWER. A known answer follows, and then END."""
    row = [ASK, *question, ANSWER]
    return row if answer is None else [*row, *answer, END]


def lesson(row):
    """What the network is shown of a row, and what it should say at each place: two tensors, each one
    shorter than the row. Only the answer and END count. At all other places it should say SKIP."""
    shown, wanted = torch.tensor(row[:-1]), torch.tensor(row[1:])
    wanted[: row.index(ANSWER)] = SKIP
    return shown, wanted


@torch.no_grad()
def reply(net, question, most=64, temperature=0.7):
    """Asks the network, and draws one piece after another until END comes, or until there are `most`
    pieces with those of the question. Returns the pieces of the answer alone."""
    net.eval()
    row = template(question)[:-1]
    begin = len(row)
    while len(row) < most:
        scores = net(torch.tensor([row]))[0, -1]
        piece = torch.multinomial((scores / temperature).softmax(0), 1).item()
        if piece == END:
            break
        row.append(piece)
    return row[begin:]


def tune(net, rows, steps):
    """Goes on training the network, with rows of questions and answers in place of the book."""
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.001)
    net.train()
    for _ in range(steps):
        some = [lesson(rows[i]) for i in torch.randint(len(rows), (32,)).tolist()]
        # Rows of different lengths become one table. What fills up the short ones does not count.
        shown = pad_sequence([s for s, _ in some], batch_first=True)
        wanted = pad_sequence([w for _, w in some], batch_first=True, padding_value=SKIP)
        loss = F.cross_entropy(net(shown).flatten(0, 1), wanted.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


def question_about(who):
    return f"Tell me about {'' if who == 'Alice' else 'the '}{who}."


def examples(book):
    """Pairs of a question and an answer: every sentence of the book that names one of them."""
    text = " ".join(book.split())
    for sentence in re.findall(r"(?<=[.!?\"] )[A-Z][^.!?\"*()_]{20,170}[.!?]", text):
        for who in dict.fromkeys(re.findall(rf"\b(?:{WHO})\b", sentence)):
            yield question_about(who), sentence


if __name__ == "__main__":
    import gpt  # your own

    torch.manual_seed(1)
    torch.set_num_threads(4)
    if not gpt.SAVED.exists():
        sys.exit("There is no gpt.pt yet. Let gpt.py learn first: python3 gpt.py")
    net, names, pairs = gpt.load()
    numbers = lambda text: [names.index(piece) for piece in gpt.cut(text, pairs) if piece in names]
    book = Path(__file__).with_name("book.txt").read_text(encoding="utf-8")
    rows = [template(numbers(q), numbers(a)) for q, a in examples(book)]
    rows = [row for row in rows if 2 < len(row) <= gpt.BACK]
    if not rows:
        sys.exit("The rows are empty. Begin with template.")
    if not len(lesson(rows[0])[0]):
        sys.exit("There is nothing to learn from yet. Go on with lesson.")
    print(f"{len(rows)} questions with their answers, such as this one:")
    print("".join(names[n] for n in rows[0]), "\n")
    for i in range(4):
        if i:
            tune(net, rows, 100)
        named, stopped, said = 0, 0, {}
        for who in WHO.split("|") * 5:
            question = numbers(question_about(who))
            answer = reply(net, question)
            said[who] = "".join(names[n] for n in answer)
            named += who in said[who]
            stopped += len(question) + 2 + len(answer) < gpt.BACK
        print(f"=== After {i * 100} steps, of 60 answers {named} name who was asked about,", end=" ")
        print(f"and {stopped} stop by themselves")
        for who in "Alice", "Queen", "Mock Turtle":
            print(f"{question_about(who)}\n    {' '.join(said[who].split())}")
        print(flush=True)
