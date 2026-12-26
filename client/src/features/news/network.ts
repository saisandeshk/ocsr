/** Small enough to be read in one go, and to train while one watches. */
export const network = `# Press Ctrl+Enter. Every line says the shape of what it made, and the loss becomes a curve.
# Then change something, dim or lr, and run it again: the curves lie over each other.
import torch
import torch.nn.functional as F
from torch import nn

text = open(__file__).read()  # it learns to write itself
letters = sorted(set(text))
data = torch.tensor([letters.index(c) for c in text])
n, block = len(letters), 32
dim = 64
lr = 3e-3


class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.ask = nn.Linear(dim, 3 * dim)

    def forward(self, x):
        q, k, v = self.ask(x).chunk(3, dim=-1)
        scores = q @ k.mT / dim**0.5
        later = torch.ones(block, block).triu(1).bool()
        scores = scores.masked_fill(later, -torch.inf)
        weights = scores.softmax(-1)
        return x + weights @ v


net = nn.Sequential(nn.Embedding(n, dim), Attention(), nn.Linear(dim, n))
opt = torch.optim.AdamW(net.parameters(), lr=lr)
for step in range(601):
    at = torch.randint(len(data) - block, (32, 1)) + torch.arange(block)
    x, y = data[at], data[at + 1]
    out = net(x)
    loss = F.cross_entropy(out.mT, y)
    opt.zero_grad()
    loss.backward()
    opt.step()
    if step % 20 == 0:
        print(f"step {step} loss {loss.item():.3f}")
`;
