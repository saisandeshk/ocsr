#include <stdbool.h>
#include <stdint.h>

uint16_t alu(uint16_t a, uint16_t b, bool copy_b);

struct registers {
    uint16_t r[4];
    unsigned pc;
};

struct control {
    unsigned x, y, to;
    bool write, copy_y;
};

struct reads {
    uint16_t x, y;
};

struct reads tick(struct registers *r, struct control c)
{
    /* Before the edge: everything is computed from the old state. */
    struct reads read = { r->r[c.x], r->r[c.y] };
    struct registers next = *r;
    if (c.write) {
        next.r[c.to] = alu(read.x, read.y, c.copy_y);
    }
    next.pc++;
    /* The edge. */
    *r = next;
    return (struct reads){ r->r[c.x], r->r[c.y] };
}

int main(void)
{
    struct registers r = { { 0, 3, 5, 0 }, 0 };
    struct reads read = tick(&r, (struct control){ .x = 1, .y = 2, .to = 1, .write = true });
    return read.x == 3 && read.y == 5 && r.r[1] == 8 && r.pc == 1 ? 0 : 1;
}
