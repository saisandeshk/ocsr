#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NAMES = 32, FILES = 16, BLOCKS = 64, FILE_BLOCKS = 8, NAME_LENGTH = 27 };

struct entry {
    char name[NAME_LENGTH + 1]; /* empty when nobody uses this entry */
    int inode;
};

struct inode {
    int links; /* 0 when nobody uses this inode */
    int count;
    int block[FILE_BLOCKS];
};

struct fs {
    struct entry entry[NAMES];
    struct inode inode[FILES];
    bool used[BLOCKS];
};

struct fs *fs_new(void)
{
    return calloc(1, sizeof(struct fs));
}

static struct entry *entry_of(const struct fs *fs, const char *name)
{
    for (int i = 0; i < NAMES; i++)
        if (fs->entry[i].name[0] && strcmp(fs->entry[i].name, name) == 0)
            return (struct entry *)&fs->entry[i];
    return NULL;
}

/* An entry for a new name, or NULL when it cannot be used or there is no room. */
static struct entry *entry_for(struct fs *fs, const char *name)
{
    size_t length = strlen(name);
    if (length == 0 || length > NAME_LENGTH || entry_of(fs, name))
        return NULL;
    for (int i = 0; i < NAMES; i++)
        if (!fs->entry[i].name[0])
            return &fs->entry[i];
    return NULL;
}

int fs_used(const struct fs *fs)
{
    int n = 0;
    for (int b = 0; b < BLOCKS; b++)
        n += fs->used[b];
    return n;
}

int fs_create(struct fs *fs, const char *name, int blocks)
{
    struct entry *e = entry_for(fs, name);
    int inode = 0;
    while (inode < FILES && fs->inode[inode].links)
        inode++;
    /* Everything is checked before anything is taken, so that nothing has to be given back. */
    if (!e || inode == FILES || blocks < 0 || blocks > FILE_BLOCKS || blocks > BLOCKS - fs_used(fs))
        return -1;
    struct inode *file = &fs->inode[inode];
    file->links = 1;
    file->count = 0;
    for (int b = 0; file->count < blocks; b++)
        if (!fs->used[b]) {
            fs->used[b] = true;
            file->block[file->count++] = b;
        }
    strcpy(e->name, name);
    e->inode = inode;
    return inode;
}

int fs_find(const struct fs *fs, const char *name)
{
    struct entry *e = entry_of(fs, name);
    return e ? e->inode : -1;
}

bool fs_link(struct fs *fs, const char *from, const char *to)
{
    int inode = fs_find(fs, from);
    struct entry *e = entry_for(fs, to);
    if (inode < 0 || !e)
        return false;
    strcpy(e->name, to);
    int copy = 0;
    while (copy < FILES && fs->inode[copy].links)
        copy++;
    if (copy == FILES) {
        e->name[0] = '\0';
        return false;
    }
    fs->inode[copy] = fs->inode[inode];
    fs->inode[copy].links = 1;
    e->inode = copy;
    return true;
}

bool fs_remove(struct fs *fs, const char *name)
{
    struct entry *e = entry_of(fs, name);
    if (!e)
        return false;
    e->name[0] = '\0';
    struct inode *file = &fs->inode[e->inode];
    if (--file->links == 0) /* that was the last name */
        for (int n = 0; n < file->count; n++)
            fs->used[file->block[n]] = false;
    return true;
}

int fs_links(const struct fs *fs, int inode)
{
    return inode >= 0 && inode < FILES ? fs->inode[inode].links : 0;
}

int fs_block(const struct fs *fs, int inode, int n)
{
    return fs_links(fs, inode) && n >= 0 && n < fs->inode[inode].count ? fs->inode[inode].block[n] : -1;
}

void fs_delete(struct fs *fs)
{
    free(fs);
}

static void show(const struct fs *fs, const char *what)
{
    printf("%-12s used:", what);
    for (int b = 0; b < BLOCKS; b++)
        if (fs->used[b])
            printf(" %d", b);
    putchar('\n');
}

int main(void)
{
    struct fs *fs = fs_new();
    if (!fs)
        return 1;
    fs_create(fs, "a", 3);
    show(fs, "create a");
    fs_link(fs, "a", "b");
    show(fs, "link a b");
    fs_remove(fs, "a");
    show(fs, "remove a");
    fs_remove(fs, "b");
    show(fs, "remove b");
    fs_delete(fs);
    return 0;
}
