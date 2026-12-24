#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef size_t splitter(const char *line, size_t length, size_t *lengths, size_t room);

/* The length of the field that begins here. Static, so that no client can come to depend on it. */
static size_t field_at(const char *start, const char *end)
{
    const char *comma = memchr(start, ',', (size_t)(end - start));
    return (size_t)((comma ? comma : end) - start);
}

size_t field_lengths(const char *line, size_t length, size_t *lengths, size_t room)
{
    const char *end = line + length;
    for (size_t count = 0;; line++) {
        size_t n = field_at(line, end);
        if (count < room)
            lengths[count] = n;
        count++;
        line += n;
        if (line == end)
            return count;
    }
}

/* Asks how many fields there are, makes room for them, and asks for their lengths. */
static int print_lengths(splitter *split, const char *line)
{
    size_t length = strlen(line), count = split(line, length, NULL, 0), *lengths = calloc(count ? count : 1, sizeof *lengths);
    if (!lengths) {
        fputs("dlopen: out of memory\n", stderr);
        return 1;
    }
    split(line, length, lengths, count);
    for (size_t i = 0; i < count; i++)
        printf(i ? " %zu" : "%zu", lengths[i]);
    putchar('\n');
    free(lengths);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        fputs("usage: dlopen <library> <function> <line>\n", stderr);
        return 1;
    }
    void *library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    if (!library) {
        fprintf(stderr, "dlopen: %s\n", dlerror());
        return 1;
    }
    /* A symbol may have the value NULL. Only dlerror tells whether the lookup failed. */
    dlerror();
    splitter *split = (splitter *)dlsym(library, argv[2]);
    const char *failed = dlerror();
    if (failed || !split) {
        fprintf(stderr, "dlopen: %s\n", failed ? failed : "the function has no address");
        dlclose(library);
        return 1;
    }
    int status = print_lengths(field_lengths, argv[3]);
    dlclose(library);
    return status;
}
