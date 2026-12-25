#define _GNU_SOURCE /* asprintf */
#include <dirent.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

/* One name of a regular file, kept until all of them are known. */
struct name {
    dev_t device;
    ino_t inode;
    char *path;
};

static struct {
    struct name *all;
    size_t count, room;
} names;

static bool failed; /* something could not be read */

static void *checked(void *memory)
{
    if (!memory) {
        perror("hard-links");
        exit(1);
    }
    return memory;
}

static void complain(const char *path)
{
    fprintf(stderr, "hard-links: %s: %s\n", path, strerror(errno));
    failed = true;
}

static void remember(const char *path, const struct stat *about)
{
    if (names.count == names.room) {
        names.room = names.room ? 2 * names.room : 64;
        names.all = checked(realloc(names.all, names.room * sizeof *names.all));
    }
    names.all[names.count++] = (struct name){ about->st_dev, about->st_ino, checked(strdup(path)) };
}

static const char *type_of(mode_t mode)
{
    return S_ISREG(mode) ? "file" : S_ISDIR(mode) ? "folder" : S_ISLNK(mode) ? "link" : "other";
}

static void walk(const char *folder)
{
    DIR *entries = opendir(folder);
    if (!entries) {
        complain(folder);
        return;
    }
    for (;;) {
        errno = 0; /* the end and an error look the same but for this */
        const struct dirent *entry = readdir(entries);
        if (!entry)
            break;
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0)
            continue;
        char *path;
        if (asprintf(&path, "%s/%s", folder, entry->d_name) < 0)
            checked(NULL);
        struct stat about; /* the type comes from here: not every file system puts it into the entry */
        if (lstat(path, &about) < 0) {
            complain(path);
        } else {
            printf("%s %jd %ju %ju %s\n", type_of(about.st_mode), (intmax_t)about.st_size, (uintmax_t)about.st_nlink,
                   (uintmax_t)about.st_ino, path);
            if (S_ISREG(about.st_mode) && about.st_nlink > 1)
                remember(path, &about);
            if (entry->d_type == DT_DIR)
                walk(path);
        }
        free(path);
    }
    if (errno)
        complain(folder);
    closedir(entries);
}

static int by_file(const void *a, const void *b)
{
    const struct name *x = a, *y = b;
    if (x->device != y->device)
        return x->device < y->device ? -1 : 1;
    if (x->inode != y->inode)
        return x->inode < y->inode ? -1 : 1;
    return strcmp(x->path, y->path);
}

static bool same_file(const struct name *a, const struct name *b)
{
    return a->device == b->device && a->inode == b->inode;
}

static void print_files_with_several_names(void)
{
    if (names.count)
        qsort(names.all, names.count, sizeof *names.all, by_file);
    for (size_t first = 0, next; first < names.count; first = next) {
        for (next = first + 1; next < names.count && same_file(&names.all[first], &names.all[next]); next++)
            ;
        if (next - first < 2)
            continue; /* its other names are outside of this tree */
        printf("same %s", names.all[first].path);
        for (size_t i = first + 1; i < next; i++)
            printf(" = %s", names.all[i].path);
        printf("\n");
    }
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: hard-links FOLDER\n");
        return 1;
    }
    walk(argv[1]);
    print_files_with_several_names();
    for (size_t i = 0; i < names.count; i++)
        free(names.all[i].path);
    free(names.all);
    return failed ? 1 : 0;
}
