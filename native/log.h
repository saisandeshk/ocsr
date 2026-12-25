// The log the shim writes and the recorder reads.
#include <stdint.h>
enum { LOG_SIZE = 1 << 14, KEPT_SIZE = 1 << 20, LOG_ALLOC = 1, LOG_FREE, LOG_MOVED, LOG_WROTE, LOG_MAP, LOG_UNMAP, LOG_OPEN, LOG_DROP };
enum { MAP_IS_FILE = 1, MAP_IS_SHARED = 2, MAP_IS_BREAK = 4 };   // `from` of a LOG_MAP: what it holds comes from a file, others may change it, the program moved the end of its heap
// What a new block held when the program got it: `held` bytes from `from` on, with a copy at `kept` in log_t.kept, going round.
typedef struct { uint32_t op, held; uint64_t at, size, more, from, kept; } entry_t;
// `out` is where the program keeps its stdout. `owner`: the process whose log this is, once it is clear which one is recorded.
typedef struct { uint64_t written, read, kept_written, kept_read, out; uint32_t full, owner; entry_t entry[LOG_SIZE]; uint8_t kept[KEPT_SIZE]; } log_t;
