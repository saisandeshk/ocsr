"""flash.py: attention on a small GPU, without ever holding its matrix."""

import tracemalloc

import numpy as np

# ---- The GPU. Read it once, and leave it as it is.


class Large:
    """A matrix in the large and slow memory of the GPU. A program sees its shape, and nothing else."""

    def __init__(self, numbers):
        self.numbers = np.array(numbers, np.float32)
        self.shape = self.numbers.shape


class Program:
    """One of the programs of a launch. It knows its number, and it can load and store."""

    def __init__(self, gpu, number):
        self.gpu, self.number = gpu, number

    def load(self, matrix, first, rows):
        """Copies rows into the fast memory, from row `first` on. There are always as many as asked for:
        behind the end of the matrix they are full of zeros."""
        there = matrix.numbers[first : first + rows]
        tile = np.zeros((rows, matrix.shape[1]), np.float32)
        tile[: len(there)] = there
        self.gpu.loaded += there.nbytes
        return tile

    def store(self, matrix, first, tile):
        """Copies a tile into the large memory, from row `first` on, without rows behind the end."""
        there = matrix.numbers[first : first + len(tile)]
        there[:] = tile[: len(there)]
        self.gpu.stored += there.nbytes


class Gpu:
    """Runs a kernel as often as the grid says, counts what is moved, and measures what is held."""

    ROOM = 512 * 1024  # bytes of fast memory for a program: registers and shared memory together

    def __init__(self):
        self.loaded = self.stored = self.held = 0

    def launch(self, kernel, grid, *given):
        for number in range(grid):
            tracemalloc.start()
            kernel(Program(self, number), *given)
            held = tracemalloc.get_traced_memory()[1]  # the most at any moment
            tracemalloc.stop()
            self.held = max(self.held, held)
            if held > self.ROOM:
                room = f"has room for {self.ROOM // 1024}"
                raise MemoryError(f"program {number} held {held // 1024} KiB, and {room}")


# ---- The kernel. This is yours.


def flash(program, q, k, v, out, tile, causal):
    """Attention for one tile of queries: the rows from program.number * tile on.

    q, k, v and out are in the large memory, and a row belongs to a word. With `causal`, a word may look
    only at itself and at the words before it.

    The keys and values come by in tiles. Of all scores seen so far, each query keeps only the largest, the sum
    of their exponentials measured from it, and the sum of the values, each times its exponential."""
    words, size = k.shape
    first = program.number * tile
    rows = np.arange(first, first + tile)[:, None]
    query = program.load(q, first, tile) / np.sqrt(size, dtype=np.float32)
    top = np.full((tile, 1), -np.inf, np.float32)
    total = np.zeros((tile, 1), np.float32)
    answer = np.zeros((tile, v.shape[1]), np.float32)
    end = min(words, first + tile) if causal else words
    for begin in range(0, end, tile):
        columns = np.arange(begin, begin + tile)[None, :]
        query = program.load(q, first, tile) / np.sqrt(size, dtype=np.float32)
        scores = query @ program.load(k, begin, tile).T
        scores[:, columns[0] >= words] = -np.inf  # behind the end there are no words, only zeros
        if causal:
            scores[columns > rows] = -np.inf
        new = np.maximum(top, scores.max(axis=1, keepdims=True))
        shrink = np.exp(top - new)
        weights = np.exp(scores - new)
        total = total * shrink + weights.sum(axis=1, keepdims=True)
        answer = answer * shrink + weights @ program.load(v, begin, tile)
        top = new
    program.store(out, first, answer / total)


def attention(gpu, q, k, v, tile=64, causal=False):
    """Launches the kernel, and gives back what it has stored."""
    q, k, v = Large(q), Large(k), Large(v)
    out = Large(np.zeros((q.shape[0], v.shape[1])))
    grid = -(-q.shape[0] // tile)  # as many programs as there are tiles, rounded up
    gpu.launch(flash, grid, q, k, v, out, tile, causal)
    return out.numbers


if __name__ == "__main__":
    draw = np.random.default_rng(1)
    for words in 100, 300, 1000, 5000:
        q, k, v = draw.normal(size=(3, words, 64))
        gpu = Gpu()
        try:
            attention(gpu, q, k, v, causal=True)
            print(f"{words:5} words: {gpu.loaded / 1e6:6.1f} MB loaded,", end=" ")
            print(f"{gpu.stored / 1e6:4.1f} MB stored, never more than {gpu.held // 1024} KiB held")
        except MemoryError as error:
            print(f"{words:5} words: {error}")
