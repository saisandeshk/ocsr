// Loaded into strace, and into nothing that it watches (strace.ts). For each function on the stack strace asks for its name, and
// that goes through every symbol of the C library, one after the other: most of the time that watching takes. The desk needs only
// the addresses, so the answer is that there is no name. A strace is built with libunwind or with libdw; here are both.
#define _GNU_SOURCE
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#define NONE (-10)
int _Ux86_64_get_proc_name(void *cursor, char *name, unsigned long size, unsigned long *offset) {
  (void)cursor, (void)name, (void)size, (void)offset;
  return NONE;
}
int _Uaarch64_get_proc_name(void *cursor, char *name, unsigned long size, unsigned long *offset) {
  (void)cursor, (void)name, (void)size, (void)offset;
  return NONE;
}
const char *dwfl_module_addrinfo(void *module, unsigned long at, unsigned long *offset, void *symbol, unsigned *section,
                                 void **elf, unsigned long *bias) {
  (void)module, (void)at, (void)symbol, (void)section, (void)elf, (void)bias;
  if (offset) *offset = 0;
  return 0;
}

// When a signal has ended the program, strace ends by the same one. Where the system collects crashes, it would take this for one
// more, and need a second for it.
int raise(int signal) {
  prctl(PR_SET_DUMPABLE, 0);
  return (int)syscall(SYS_tgkill, getpid(), gettid(), signal);
}
