#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* What the two programs share. */
struct record {
    uint32_t revision;
    char status[32];
};

/* Stores a record in the object with this name. Returns the exit status. */
static int write_record(const char *name, uint32_t revision, const char *status)
{
    (void)name, (void)revision, (void)status;
    return 0;
}

/* Prints the record in the object with this name, and removes the name. Returns the exit status. */
static int read_record(const char *name)
{
    (void)name;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 5 && strcmp(argv[1], "write") == 0)
        return write_record(argv[2], strtoul(argv[3], NULL, 10), argv[4]);
    if (argc == 3 && strcmp(argv[1], "read") == 0)
        return read_record(argv[2]);
    fprintf(stderr, "usage: shared-memory write name revision status | shared-memory read name\n");
    return 2;
}
