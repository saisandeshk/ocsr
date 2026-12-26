/* A processor in C: it runs the bytes that a compiler has made. */
#define _GNU_SOURCE
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>

/* The numbers of the registers, as they stand in the bytes. */
enum { RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI };

struct cpu {
    uint64_t reg[8];
    const uint8_t *code;       /* the bytes of the function */
    size_t size;               /* and how many there are */
    size_t next;               /* where the next byte to read is: the program counter */
    bool zero, sign, overflow; /* the flags: what the last comparison has found out */
};

/* Takes the next byte of the code. Behind the end there are only zeros. */
static uint8_t fetch(struct cpu *c)
{
    size_t at = c->next++;
    return at < c->size ? c->code[at] : 0;
}

/* Takes a number of four bytes. The lowest byte comes first. */
static uint32_t fetch4(struct cpu *c)
{
    uint32_t n = 0;
    for (int i = 0; i < 4; i++)
        n |= (uint32_t)fetch(c) << 8 * i;
    return n;
}

/* Keeps for the jumps what the difference a - b says, and returns it. */
static uint64_t subtract(struct cpu *c, uint64_t a, uint64_t b)
{
    int64_t d;
    c->overflow = __builtin_sub_overflow((int64_t)a, (int64_t)b, &d);
    c->zero = d == 0;
    c->sign = d < 0;
    return d;
}

static uint64_t add(struct cpu *c, uint64_t a, uint64_t b)
{
    int64_t s;
    c->overflow = __builtin_add_overflow((int64_t)a, (int64_t)b, &s);
    c->zero = s == 0;
    c->sign = s < 0;
    return s;
}

/* Whether the jump with this number is taken. */
static bool holds(const struct cpu *c, uint8_t op, bool *known)
{
    bool less = c->sign != c->overflow;
    switch (op) {
    case 0x74: return c->zero;
    case 0x75: return !c->zero;
    case 0x7c: return less;
    case 0x7d: return !less;
    case 0x7e: return less || c->zero;
    case 0x7f: return !less && !c->zero;
    }
    *known = false;
    return false;
}

/* The instructions that begin with 48: they work with whole registers of 64 bits. */
static bool wide(struct cpu *c)
{
    uint8_t op = fetch(c);
    if (op == 0x0f) {
        if (fetch(c) != 0xaf)
            return false;
        uint8_t m = fetch(c);
        if (m >> 6 != 3)
            return false;
        c->reg[m >> 3 & 7] *= c->reg[m & 7]; /* imul has its registers the other way round */
        return true;
    }
    uint8_t m = fetch(c);
    if (m >> 6 != 3) /* a place in memory */
        return false;
    int middle = m >> 3 & 7;
    uint64_t *to = &c->reg[op == 0x83 ? m & 7 : middle], from = c->reg[m & 7];
    if (op == 0x83) {
        from = (int64_t)(int8_t)fetch(c);
        op = middle == 0 ? 0x01 : middle == 5 ? 0x29 : middle == 7 ? 0x39 : 0;
    }
    switch (op) {
    case 0x01: *to = add(c, *to, from); return true;
    case 0x29: *to = subtract(c, *to, from); return true;
    case 0x39: subtract(c, *to, from); return true;
    case 0x85: subtract(c, *to & from, 0); return true;
    case 0x89: *to = from; return true;
    }
    return false;
}

/* Runs the function in these bytes with the arguments a and b. True when it came to its ret: then
   *result is what it returned. False when there was an instruction that it does not know. */
bool run(const uint8_t *code, size_t size, int64_t a, int64_t b, int64_t *result)
{
    struct cpu c = { .code = code, .size = size };
    c.reg[RDI] = a;
    c.reg[RSI] = b;
    for (;;) {
        size_t begin = c.next;
        uint8_t op = fetch(&c);
        bool known = true;
        if (op == 0xc3) { /* ret */
            *result = c.reg[RAX];
            return true;
        } else if (op >= 0xb8 && op <= 0xbf) { /* mov: a number of four bytes into a register */
            c.reg[op - 0xb8] = fetch4(&c);
        } else if (op == 0x48) {
            known = wide(&c);
        } else {
            bool taken = op == 0xeb || holds(&c, op, &known);
            int8_t way = fetch(&c);
            if (taken)
                c.next += way;
        }
        if (!known) {
            printf("at byte %zu: %02x begins no instruction that it knows\n", begin, op);
            return false;
        }
    }
}

/* The same bytes, run by the processor of this machine. */
static int64_t really(const uint8_t *code, size_t size, int64_t a, int64_t b)
{
    void *page = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (page == MAP_FAILED)
        return 0;
    memcpy(page, code, size);
    mprotect(page, size, PROT_READ | PROT_EXEC); /* from now on they are a program and no longer data */
    int64_t (*function)(int64_t, int64_t) = (int64_t (*)(int64_t, int64_t))page;
    int64_t result = function(a, b);
    munmap(page, size);
    return result;
}

/* What gcc -Og -fcf-protection=none makes of four functions. objdump -d says it like this. */

/* long answer(void) { return 42; } */
static const uint8_t answer[] = {
    0xb8, 0x2a, 0x00, 0x00, 0x00, /*  0: mov $42,%eax */
    0xc3,                         /*  5: ret */
};
/* long larger(long a, long b) { if (a < b) return b; return a; } */
static const uint8_t larger[] = {
    0x48, 0x39, 0xf7, /*  0: cmp %rsi,%rdi */
    0x7c, 0x04,       /*  3: jl 9 */
    0x48, 0x89, 0xf8, /*  5: mov %rdi,%rax */
    0xc3,             /*  8: ret */
    0x48, 0x89, 0xf0, /*  9: mov %rsi,%rax */
    0xc3,             /* 12: ret */
};
/* long factorial(long n) { long r = 1; while (n > 1) { r *= n; n--; } return r; } */
static const uint8_t factorial[] = {
    0xb8, 0x01, 0x00, 0x00, 0x00, /*  0: mov $1,%eax */
    0xeb, 0x11,                   /*  5: jmp 24 */
    0x66, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00, 0x00, 0x00, /* 7: nothing, it fills a gap */
    0x48, 0x0f, 0xaf, 0xc7, /* 16: imul %rdi,%rax */
    0x48, 0x83, 0xef, 0x01, /* 20: sub $1,%rdi */
    0x48, 0x83, 0xff, 0x01, /* 24: cmp $1,%rdi */
    0x7f, 0xf2,             /* 28: jg 16 */
    0xc3,                   /* 30: ret */
};
/* long rest(long a, long b) { while (a >= b) a -= b; return a; } */
static const uint8_t rest[] = {
    0x48, 0x89, 0xf8, /*  0: mov %rdi,%rax */
    0xeb, 0x06,       /*  3: jmp 11 */
    0x0f, 0x1f, 0x00, /*  5: nothing */
    0x48, 0x29, 0xf0, /*  8: sub %rsi,%rax */
    0x48, 0x39, 0xf0, /* 11: cmp %rsi,%rax */
    0x7d, 0xf8,       /* 14: jge 8 */
    0xc3,             /* 16: ret */
};

static void both(const char *call, const uint8_t *code, size_t size, int64_t a, int64_t b)
{
    int64_t mine;
    printf("%s\n", call);
    if (run(code, size, a, b, &mine))
        printf("%8lld  says your processor\n", (long long)mine);
    printf("%8lld  says the real one\n", (long long)really(code, size, a, b));
}

int main(void)
{
    both("answer()", answer, sizeof answer, 0, 0);
    both("larger(3, 8)", larger, sizeof larger, 3, 8);
    both("factorial(5)", factorial, sizeof factorial, 5, 0);
    both("rest(100, 7)", rest, sizeof rest, 100, 7);
    return 0;
}
