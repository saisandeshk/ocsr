// The log the shim writes and the recorder reads.
#include <stdint.h>
enum { LOG_SIZE = 1 << 14, LOG_ALLOC = 1, LOG_FREE, LOG_MOVED, LOG_WROTE, LOG_MAP, LOG_UNMAP };
typedef struct { uint32_t op; uint64_t at, size, more; } entry_t;
typedef struct { uint64_t written, read; uint32_t full; entry_t entry[LOG_SIZE]; } log_t;
