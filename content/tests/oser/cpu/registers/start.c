#include <stdbool.h>
#include <stdint.h>

struct registers {
    uint16_t r[4];
    unsigned pc;
};

struct control {
    unsigned x, y; /* the registers that are read, 0 to 3 */
    unsigned to;   /* the register that is written */
    bool write;    /* or none is */
    bool copy_y;   /* write the value of y, not the sum */
};

struct reads {
    uint16_t x, y;
};

/* One tick of the clock. The result is what the two reads gave. */
struct reads tick(struct registers *r, struct control c)
{
    (void)r, (void)c;
    return (struct reads){ 0, 0 };
}

int main(void)
{
    return 0;
}
