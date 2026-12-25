#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct mapping {
    unsigned long start, end, offset;
    char permissions[5];
    char *path; /* the rest of the line, empty for anonymous memory */
};

/* Takes one line of a maps file apart. The path stays in the line. */
static bool read_mapping(char *line, struct mapping *m)
{
    int path = 0;
    line[strcspn(line, "\n")] = '\0';
    if (sscanf(line, "%lx-%lx %4s %lx %*s %*s %n", &m->start, &m->end, m->permissions, &m->offset, &path) != 4)
        return false;
    m->path = line + path;
    m->path[strcspn(m->path, " ")] = '\0';
    return true;
}

static void print_programs(FILE *maps)
{
    char *line = NULL;
    size_t room = 0;
    struct mapping m;
    while (getline(&line, &room, maps) > 0)
        if (read_mapping(line, &m) && strchr(m.permissions, 'x') && m.path[0] == '/')
            printf("%08lx-%08lx %s %08lx %s\n", m.start, m.end, m.permissions, m.offset, m.path);
    free(line);
}

static void print_place(FILE *maps, const char *text)
{
    unsigned long address = strtoul(text, NULL, 16);
    char *line = NULL;
    size_t room = 0;
    bool found = false;
    struct mapping m;
    rewind(maps);
    while (!found && getline(&line, &room, maps) > 0)
        found = read_mapping(line, &m) && m.start <= address && address < m.end;
    if (found)
        printf("%s %s %s\n", text, m.permissions, m.path[0] ? m.path : "anonymous");
    else
        printf("%s not mapped\n", text);
    free(line);
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: mapview pid [address]...\n");
        return 2;
    }
    char path[64];
    snprintf(path, sizeof path, "/proc/%s/maps", argv[1]);
    FILE *maps = fopen(path, "r");
    if (!maps) {
        fprintf(stderr, "mapview: %s: %s\n", path, strerror(errno));
        return 1;
    }
    if (argc == 2)
        print_programs(maps);
    for (int i = 2; i < argc; i++)
        print_place(maps, argv[i]);
    fclose(maps);
    return 0;
}
