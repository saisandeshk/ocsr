#define _DEFAULT_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

static const char *kind_of(mode_t mode)
{
    return S_ISREG(mode) ? "file" : S_ISDIR(mode) ? "directory" : S_ISLNK(mode) ? "link" : "other";
}

/* The kind of an entry. Only when the directory does not say it is the file itself asked. */
static const char *kind(DIR *dir, const struct dirent *entry)
{
    struct stat st;
    if (entry->d_type != DT_UNKNOWN)
        return kind_of(DTTOIF(entry->d_type));
    if (fstatat(dirfd(dir), entry->d_name, &st, AT_SYMLINK_NOFOLLOW) < 0)
        return "other";
    return kind_of(st.st_mode);
}

/* Prints the entries of a directory. Returns 0, or -1 with the reason in errno. */
static int list(const char *path)
{
    DIR *dir = opendir(path);
    if (!dir)
        return -1;
    struct dirent *entry;
    /* NULL means the end or a failure. Only errno tells them apart. */
    while (errno = 0, entry = readdir(dir))
        if (strcmp(entry->d_name, ".") != 0 && strcmp(entry->d_name, "..") != 0)
            printf("%s %s\n", kind(dir, entry), entry->d_name);
    int why = errno;
    closedir(dir);
    errno = why;
    return why ? -1 : 0;
}

int main(int argc, char **argv)
{
    const char *path = argc > 1 ? argv[1] : ".";
    if (list(path) < 0) {
        fprintf(stderr, "list: %s: %s\n", path, strerror(errno));
        return 1;
    }
    return 0;
}
