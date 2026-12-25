// Everything the recorder knows about x86-64: registers, breakpoints, and enough of the instruction encoding to
// tell how long an instruction is, where it stores, and how to run a copy of it somewhere else.
// To support another processor, write this file again for it.
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/syscall.h>
#include <sys/user.h>

typedef struct user_regs_struct regs_t;
#define PC(r) ((r)->rip)
#define SP(r) ((r)->rsp)
#define FIRST_ARGUMENT(r) ((r)->rdi)
#define THREAD_BASE(r) ((r)->fs_base)
static const uint8_t TRAP[] = {0xCC};
enum { TRAP_SIZE = 1, SLOT = 32, REGS = 17 };

// What a call to the system that has just returned did to memory: it took `lost`, or gave `got`. Before it returns its result reads as an error.
static bool memory_call(const regs_t *r, uint64_t lost[2], uint64_t got[2], int *flags) {
    if (r->rax > -4096UL) return false;
    if (r->orig_rax == SYS_munmap || r->orig_rax == SYS_mremap) lost[0] = r->rdi, lost[1] = r->rsi;
    if (r->orig_rax == SYS_mremap || (r->orig_rax == SYS_mmap && r->rdx & PROT_READ)) got[0] = r->rax, got[1] = r->orig_rax == SYS_mmap ? r->rsi : r->rdx;
    *flags = r->orig_rax == SYS_mmap ? r->r10 : MAP_PRIVATE | MAP_ANONYMOUS;
    return lost[1] || got[1];
}

// Registers by their DWARF numbers.
static uint64_t reg_value(const regs_t *r, int n) {
    const uint64_t v[REGS] = {r->rax, r->rdx, r->rcx, r->rbx, r->rsi, r->rdi, r->rbp, r->rsp, r->r8, r->r9, r->r10, r->r11, r->r12, r->r13, r->r14, r->r15, r->rip};
    return n >= 0 && n < REGS ? v[n] : 0;
}

static bool vectors(int tid, uint8_t *out) { struct user_fpregs_struct f; if (ptrace(PTRACE_GETFPREGS, tid, 0, &f)) return false; memcpy(out, f.xmm_space, 256); return true; }

// Where functions leave their result: rax, rdx, then xmm0 and xmm1, then the top two of the x87 stack for long double.
enum { RESULT_INT = 1, RESULT_FLOAT = 2, RESULT_LONG = 4 };
static int results(int tid, const regs_t *r, int mask, uint8_t *out) {
    struct user_fpregs_struct f; memcpy(out, &r->rax, 8); memcpy(out + 8, &r->rdx, 8);
    if (!(mask & (RESULT_FLOAT | RESULT_LONG)) || ptrace(PTRACE_GETFPREGS, tid, 0, &f)) return 16;
    memcpy(out + 16, f.xmm_space, 32); memcpy(out + 48, f.st_space, 32); return 80;
}

typedef struct {
    int len;                       // bytes, 0 when the instruction is not understood
    enum { NEXT, JUMP, BRANCH, CALL, RETURN, OTHER } flow;
    bool near_target;              // the target is `target`, relative to the start of the instruction
    int64_t target;
    int modrm, disp, disp_size;    // offsets into the instruction, 0 when absent
    bool pc_relative;
    int store;                     // bytes written to memory, 0 for none or when they cannot be told (a masked store)
    bool repeat;                   // …times rcx (rep stos, rep movs)
    int base, index, scale; int64_t offset; bool thread_local_;
} insn_t;

static const int dwarf_of[16] = {0, 2, 1, 3, 7, 6, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15};

static insn_t decode(const uint8_t *code) {
    insn_t i = {.base = -1, .index = -1}; const uint8_t *p = code; int rex = 0, map = 0, prefix = 0; bool word = false, vex = false; const insn_t unknown = {0};
    for (;; p++) {
        if (*p == 0x66) word = true, prefix = prefix ? prefix : 0x66;
        else if (*p == 0xF2 || *p == 0xF3) prefix = *p;
        else if (*p == 0x64) i.thread_local_ = true;
        else if (*p != 0x2E && *p != 0x36 && *p != 0x3E && *p != 0x26 && *p != 0x65 && *p != 0xF0) break;
        if (p - code > 10) return unknown;
    }
    if ((*p & 0xF0) == 0x40) rex = *p++;
    int op = *p++, imm = 0, vector = 0, scale = 1; bool modrm = false, wide = rex & 8, masked = false;   // `scale`: AVX-512 counts short distances in units of what it moves
    if (op == 0xC5 || op == 0xC4) {   // VEX: the prefixes folded into one
        int a = *p++, b = a; vex = true; map = 1; rex = a & 0x80 ? 0 : 4;
        if (op == 0xC4) { map = a & 31; rex = (a & 0x80 ? 0 : 4) | (a & 0x40 ? 0 : 2) | (a & 0x20 ? 0 : 1); b = *p++; wide = b & 0x80; }
        prefix = (const int[]){0, 0x66, 0xF3, 0xF2}[b & 3]; word = b & 4; op = *p++;
        if (map < 1 || map > 3) return unknown;
    } else if (op == 0x62) {          // EVEX, for AVX-512
        const int a = *p++, b = *p++, c = *p++; vex = true; map = a & 7; rex = (a & 0x80 ? 0 : 4) | (a & 0x40 ? 0 : 2) | (a & 0x20 ? 0 : 1);
        prefix = (const int[]){0, 0x66, 0xF3, 0xF2}[b & 3]; wide = b & 0x80; vector = 16 << (c >> 5 & 3); masked = c & 7; op = *p++;
        if (map < 1 || map == 4 || map > 6 || vector > 64) return unknown;
    }
    else if (op == 0x0F) { map = 1; op = *p++; if (op == 0x38) map = 2, op = *p++; else if (op == 0x3A) map = 3, op = *p++; }
    const int size = wide ? 8 : word && !vex ? 2 : 4, low = op & 7; const int imm_size = size == 2 ? 2 : 4;

    if (map == 0) {
        if (op < 0x40) { if (low < 4) modrm = true; else if (low == 4) imm = 1; else if (low == 5) imm = imm_size; else return unknown; if (low < 2 && op < 0x38) i.store = low ? size : 1; }
        else if (op < 0x50) return unknown;
        else if (op < 0x60 || (op >= 0x90 && op < 0x9A) || (op >= 0x9B && op < 0xA0) || op == 0xC9 || op == 0xCC || op == 0xF5 || (op >= 0xF8 && op < 0xFE)) ;
        else if (op >= 0xA4 && op < 0xA8) { if (op < 0xA6) i.store = low == 4 ? 1 : size; }
        else if (op >= 0xAA && op < 0xB0) { if (op < 0xAC) i.store = op == 0xAA ? 1 : size; }
        else if (op == 0x63 || (op >= 0x84 && op < 0x8F)) { modrm = true; if (op >= 0x86 && op <= 0x89) i.store = op & 1 ? size : 1; }
        else if (op == 0x68 || op == 0xA9) imm = op == 0x68 ? 4 : imm_size;
        else if (op == 0x69) modrm = true, imm = imm_size;
        else if (op == 0x6A || op == 0xA8 || (op >= 0xB0 && op < 0xB8)) imm = 1;
        else if (op == 0x6B) modrm = true, imm = 1;
        else if (op >= 0x70 && op < 0x80) i.flow = BRANCH, imm = 1;
        else if (op == 0x80 || op == 0x83) { modrm = true; imm = 1; if ((p[0] >> 3 & 7) != 7) i.store = op == 0x80 ? 1 : size; }
        else if (op == 0x81) { modrm = true; imm = imm_size; if ((p[0] >> 3 & 7) != 7) i.store = size; }
        else if (op >= 0xB8 && op < 0xC0) imm = wide ? 8 : imm_size;
        else if (op == 0xC0 || op == 0xC1) modrm = true, imm = 1, i.store = op & 1 ? size : 1;
        else if (op == 0xC2) imm = 2, i.flow = RETURN;
        else if (op == 0xC3) i.flow = RETURN;
        else if (op == 0xC6 || op == 0xC7) modrm = true, imm = op == 0xC6 ? 1 : imm_size, i.store = op & 1 ? size : 1;
        else if (op >= 0xD0 && op < 0xD4) modrm = true, i.store = op & 1 ? size : 1;
        else if (op >= 0xD8 && op < 0xE0) {   // x87: only the forms that store
            modrm = true; int r = p[0] >> 3 & 7; if (p[0] < 0xC0) i.store = op == 0xD9 && (r == 2 || r == 3) ? 4 : op == 0xDD && (r >= 1 && r <= 3) ? 8 : op == 0xDB && r == 7 ? 10 : op == 0xDB && r >= 1 && r <= 3 ? 4 : op == 0xDF && r == 7 ? 8 : op == 0xDF && r >= 1 && r <= 3 ? 2 : (op == 0xD9 && r == 7) ? 2 : 0;
        }
        else if (op == 0xE8) i.flow = CALL, imm = 4;
        else if (op == 0xE9) i.flow = JUMP, imm = 4;
        else if (op == 0xEB) i.flow = JUMP, imm = 1;
        else if (op == 0xF4) i.flow = OTHER;
        else if (op == 0xF6 || op == 0xF7) { modrm = true; int r = p[0] >> 3 & 7; if (r < 2) imm = op == 0xF6 ? 1 : imm_size; else if (r < 4) i.store = op & 1 ? size : 1; }
        else if (op == 0xFE || op == 0xFF) { modrm = true; int r = p[0] >> 3 & 7; if (r < 2) i.store = op & 1 ? size : 1; else if (r == 2) i.flow = CALL; else if (r == 4) i.flow = JUMP; else if (r != 6) return unknown; }
        else return unknown;
        if (imm && i.flow != NEXT && i.flow != RETURN && !modrm) i.near_target = true;
    } else if (map == 1) {
        const int full = vector ? vector : vex && word ? 32 : 16; modrm = true;
        if (op == 0x05 || op == 0x0B || op == 0x31 || op == 0x77 || op == 0xA2 || (op >= 0xC8 && op < 0xD0)) { modrm = false; if (op == 0x0B) i.flow = OTHER; }
        else if (op >= 0x80 && op < 0x90) modrm = false, i.flow = BRANCH, imm = 4, i.near_target = true;
        else if (op >= 0x90 && op < 0xA0) i.store = !vex ? 1 : op != 0x91 ? 0 : wide ? (prefix ? 4 : 8) : prefix ? 1 : 2;   // setcc, or kmov with AVX-512
        else if (op == 0xAE && (p[0] >> 3 & 7) == 3) i.store = 4;   // stmxcsr
        else if ((op >= 0x70 && op < 0x74) || op == 0xA4 || op == 0xAC || op == 0xC2 || (op >= 0xC4 && op < 0xC7)) imm = 1;
        else if (op == 0xBA) { imm = 1; if ((p[0] >> 3 & 7) > 4) i.store = size; }
        else if ((op < 0x10 && op > 0x01 && op != 0x0D) || (op >= 0x20 && op < 0x28) || (op > 0x31 && op < 0x40)) return unknown;
        if (op == 0xB0 || op == 0xC0) i.store = 1; else if (op == 0xB1 || op == 0xC1 || op == 0xAB || op == 0xB3 || op == 0xBB || op == 0xC3) i.store = size;
        else if (op == 0x11) i.store = prefix == 0xF3 ? 4 : prefix == 0xF2 ? 8 : full;
        else if (op == 0x29 || op == 0xE7 || op == 0x2B || (op == 0x7F && prefix)) i.store = full;
        else if (op == 0x13 || op == 0x17 || op == 0xD6 || op == 0x7F) i.store = 8;
        else if (op == 0x7E && prefix != 0xF3) i.store = wide ? 8 : 4;
        else if (op == 0xC7 && (p[0] >> 3 & 7) == 1) i.store = wide ? 16 : 8;   // cmpxchg16b
    } else if (map == 2) {
        modrm = true; if (op == 0xF1 && !vex && prefix != 0xF2) i.store = size;   // movbe
        if (vector && prefix == 0xF3 && op >= 0x10 && op < 0x36 && (op & 15) < 6) i.store = vector / (const int[]){2, 4, 8, 2, 4, 2}[op & 15];   // vpmov…: narrower on the way out
    } else if (map == 3) {
        modrm = true; imm = 1; if (op >= 0x14 && op < 0x18) i.store = op == 0x14 ? 1 : op == 0x15 ? 2 : op == 0x16 && wide ? 8 : 4;
        else if (vex && (op == 0x19 || op == 0x39)) i.store = 16; else if (vex && (op == 0x1B || op == 0x3B)) i.store = 32; else if (vex && op == 0x1D) i.store = (vector ? vector : word ? 32 : 16) / 2;
    } else { modrm = true; if (map == 5 && (op == 0x11 || op == 0x7E)) i.store = 2; }   // half precision
    if (vector) { scale = i.store ? i.store : vector; if (masked) i.store = 0; }

    if (modrm) {
        i.modrm = p - code; const int m = *p >> 6, rm = *p & 7; p++;
        if (m == 3) i.store = 0;
        else {
            if (rm == 4) { const int sib = *p++; i.scale = 1 << (sib >> 6); const int x = (sib >> 3 & 7) | (rex & 2 ? 8 : 0), b = sib & 7; if (x != 4) i.index = dwarf_of[x]; if (b == 5 && m == 0) i.disp_size = 4; else i.base = dwarf_of[b | (rex & 1 ? 8 : 0)]; }
            else if (rm == 5 && m == 0) i.pc_relative = true, i.disp_size = 4;
            else i.base = dwarf_of[rm | (rex & 1 ? 8 : 0)];
            if (m) i.disp_size = m == 1 ? 1 : 4;
            if (i.disp_size) i.disp = p - code;
            if (i.disp_size == 1) i.offset = (int8_t)*p * scale; else if (i.disp_size) { int32_t d; memcpy(&d, p, 4); i.offset = d; }
            p += i.disp_size;
        }
    } else if (i.store) {   // string instructions write through rdi
        i.base = 5; i.repeat = prefix == 0xF3;
    }
    if (i.near_target) { int32_t d = (int8_t)*p; if (imm == 4) memcpy(&d, p, 4); i.target = p - code + imm + d; }
    i.len = p - code + imm; if (op == 0x83 && map == 0 && (code[i.modrm] >> 3 & 7) == 1 && !code[i.len - 1]) i.store = 0;   // "or $0" only makes sure that a page of the stack is there
    return i;
}

// The address an instruction at `pc` is about to store to.
static uint64_t store_address(const insn_t *i, const regs_t *r, uint64_t pc) {
    return (i->pc_relative ? pc + i->len : i->base >= 0 ? reg_value(r, i->base) : 0) + (i->index >= 0 ? reg_value(r, i->index) * i->scale : 0) + i->offset + (i->thread_local_ ? r->fs_base : 0);
}
static uint64_t store_size(const insn_t *i, const regs_t *r) { return i->repeat ? i->store * r->rcx : (uint64_t)i->store; }

// Writes, for address `at`, code that does what the instruction at `from` does there and then goes on after it.
// Running this copy means a breakpoint never has to be lifted. False: this one must be stepped in place.
static bool relocate(const uint8_t *code, const insn_t *i, uint64_t from, uint64_t at, uint8_t *out) {
    uint8_t *o = out; const uint64_t next = from + i->len;
    #define REL32(to) do { const int64_t d = (int64_t)((to) - (at + (o - out) + 4)); if (d != (int32_t)d) return false; const int32_t e = d; memcpy(o, &e, 4); o += 4; } while (0)
    #define PUSH_NEXT() do { const uint32_t lo = next, hi = next >> 32; *o++ = 0x68; memcpy(o, &lo, 4); o += 4; memcpy(o, "\xC7\x44\x24\x04", 4); o += 4; memcpy(o, &hi, 4); o += 4; } while (0)
    if (!i->len || i->flow == OTHER || i->len > 15) return false;
    if (i->near_target) {
        if (i->flow == BRANCH) { const uint8_t cc = code[i->len == 2 ? 0 : i->len - 5] & 15; if (i->len != 2 && i->len != 6) return false; *o++ = 0x0F; *o++ = 0x80 | cc; REL32(from + i->target); *o++ = 0xE9; REL32(next); return true; }
        if (i->flow == CALL) PUSH_NEXT();
        *o++ = 0xE9; REL32(from + i->target); return true;
    }
    if (i->flow == CALL) { if (i->base == 7) return false; PUSH_NEXT(); }
    const int start = o - out; memcpy(o, code, i->len);
    if (i->flow == CALL) o[i->modrm] = (o[i->modrm] & ~0x38) | 4 << 3;   // call *x becomes jmp *x
    if (i->pc_relative) { const int64_t d = i->offset + (int64_t)(from - (at + start)); if (d != (int32_t)d) return false; const int32_t e = d; memcpy(o + i->disp, &e, 4); }
    o += i->len; if (i->flow == NEXT) { *o++ = 0xE9; REL32(next); }
    return true;
    #undef REL32
    #undef PUSH_NEXT
}

// Asks the stopped program itself for memory, near `hint`, by running one system call in it.
static uint64_t remote_map(int tid, uint64_t hint, uint64_t size) {
    regs_t r, saved; ptrace(PTRACE_GETREGS, tid, 0, &r); saved = r; const long word = ptrace(PTRACE_PEEKTEXT, tid, PC(&r), 0);
    ptrace(PTRACE_POKETEXT, tid, PC(&r), (word & ~0xFFFFL) | 0x050F);
    r.rax = SYS_mmap; r.rdi = hint; r.rsi = size; r.rdx = 5; r.r10 = 0x100022; r.r8 = -1; r.r9 = 0; r.orig_rax = -1;   // read and execute; private, anonymous, fixed but never replacing
    ptrace(PTRACE_SETREGS, tid, 0, &r); int st; ptrace(PTRACE_SINGLESTEP, tid, 0, 0); while (waitpid(tid, &st, __WALL) < 0) ;
    ptrace(PTRACE_GETREGS, tid, 0, &r); ptrace(PTRACE_POKETEXT, tid, PC(&saved), word); ptrace(PTRACE_SETREGS, tid, 0, &saved);
    return (int64_t)r.rax < 0 ? 0 : r.rax;
}

// How many bytes a function takes from the stack as it opens: what it pushes and what it subtracts.
static uint64_t frame_size(const uint8_t *code, uint64_t n) {
    uint64_t size = 0, probed = 0;
    for (uint64_t at = 0, k = 0; at < n && k < 32; k++) {
        const uint8_t *p = code + at; const insn_t i = decode(p); if (!i.len || i.flow == CALL || i.flow == RETURN) break;
        int32_t v; const int rex = p[0] == 0x41;
        if ((p[rex] & 0xF8) == 0x50) size += 8;                                                                                              // push
        else if (p[0] == 0x48 && p[1] == 0x83 && p[2] == 0xEC) size += p[3];                                                                  // sub $n, %rsp
        else if (p[0] == 0x48 && p[1] == 0x81 && p[2] == 0xEC) { memcpy(&v, p + 3, 4); size += (uint32_t)v; }
        else if (p[0] == 0x48 && p[1] == 0x83 && (p[2] == 0xC4 || p[2] == 0xE4) && (int8_t)p[3] < 0) size += -(int8_t)p[3];                   // add $-n, %rsp; and $-n, %rsp takes up to as much
        else if (p[0] == 0x4C && p[1] == 0x8D && p[2] == 0x9C && p[3] == 0x24) { memcpy(&v, p + 4, 4); if (v < 0) probed = size - (int64_t)v; }   // lea -n(%rsp), %r11: a large frame, taken page by page
        at += i.len;
    }
    size = probed > size ? probed : size; return size < 1 << 20 ? size : 1 << 20;
}
