The tests take `flash(program, q, k, v, out, tile, causal)` out of your file and run it on a GPU of their own, which has the same `load` and `store`. They start its programs from the last to the first, and once a single one alone.

- The numbers may be off by 0.0001 from those of the whole matrix. A different order of adding rounds differently.
- The length may be anything from 1 on, and need not be a multiple of the tile. There may be more keys than queries, but not with `causal`.
- Each program loads its queries once, and stores its answer once.
- It loads every key and every value once. With `causal` it does not load tiles that lie entirely behind its last row.
- With 4096 words of 64 numbers and a tile of 64, a program may hold 512 KiB at most. `np.zeros` and `np.full` make numbers of eight bytes, unless you ask for `np.float32`.
