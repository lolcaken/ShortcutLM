import torch as t
from torch import nn

configs = {
    "nano": (128, 8, 1, 16, 1),
    "micro": (256, 16, 2, 32, 1),
    "experimental": (512, 32, 2, 64, 2),
}


class Block(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.h = h
        self.qkv = nn.Linear(d, 3 * d, bias=False)
        self.o = nn.Linear(d, d, bias=False)
        self.up = nn.Linear(d, 2 * d, bias=False)
        self.down = nn.Linear(2 * d, d, bias=False)

    def forward(self, x):
        b, n, d = x.shape
        q, k, v = self.qkv(norm(x)).reshape(b, n, 3, self.h, -1).permute(2, 0, 3, 1, 4)
        a = nn.functional.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.o(a.transpose(1, 2).reshape(b, n, d))
        return x + self.down(self.up(norm(x)).relu())


def norm(x):
    return x * (x.square().mean(-1, keepdim=True) + 1e-5).rsqrt()


class LM(nn.Module):
    def __init__(self, n, d, h, l, b):
        super().__init__()
        self.e = nn.Embedding(n, d)
        self.p = nn.Embedding(l, d)
        self.blocks = nn.Sequential(*(Block(d, h) for _ in range(b)))
        self.out = nn.Linear(d, n, bias=False)

    def forward(self, x):
        return self.out(norm(self.blocks(self.e(x) + self.p(t.arange(x.size(1))))))
