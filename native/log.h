// The log the shim writes and the recorder reads.
#include <stdint.h>
enum { LOG_SIZE = 1 << 14, KEPT_SIZE = 1 << 20, LOG_ALLOC = 1, LOG_FREE, LOG_MOVED, LOG_WROTE, LOG_MAP, LOG_UNMAP };
// What a new block held when the program got it: `held` bytes from `from` on, with a copy at `kept` in log_t.kept, going round.
typedef struct { uint32_t op, held; uint64_t at, size, more, from, kept; } entry_t;
typedef struct { uint64_t written, read, kept_written, kept_read; uint32_t full; entry_t entry[LOG_SIZE]; uint8_t kept[KEPT_SIZE]; } log_t;
