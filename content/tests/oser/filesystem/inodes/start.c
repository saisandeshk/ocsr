#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { NAMES = 32, FILES = 16, BLOCKS = 64, FILE_BLOCKS = 8, NAME_LENGTH = 27 };

struct fs {
    int todo;
};

/* An empty directory. NULL when there is no memory. */
struct fs *fs_new(void)
{
    return NULL;
}

/* Makes a file with this many blocks and returns its inode number, or -1. */
int fs_create(struct fs *fs, const char *name, int blocks)
{
    (void)fs, (void)name, (void)blocks;
    return -1;
}

/* The inode number behind a name, or -1. */
int fs_find(const struct fs *fs, const char *name)
{
    (void)fs, (void)name;
    return -1;
}

/* Gives the file called `from` a second name. */
bool fs_link(struct fs *fs, const char *from, const char *to)
{
    (void)fs, (void)from, (void)to;
    return false;
}

bool fs_remove(struct fs *fs, const char *name)
{
    (void)fs, (void)name;
    return false;
}

/* How many names an inode has: 0 when it belongs to no file. */
int fs_links(const struct fs *fs, int inode)
{
    (void)fs, (void)inode;
    return 0;
}

/* The data block that holds block n of a file, from 0, or -1. */
int fs_block(const struct fs *fs, int inode, int n)
{
    (void)fs, (void)inode, (void)n;
    return -1;
}

/* How many of the data blocks belong to a file. */
int fs_used(const struct fs *fs)
{
    (void)fs;
    return 0;
}

void fs_delete(struct fs *fs)
{
    (void)fs;
}

int main(void)
{
    /* Create a, link it as b and remove a. Which blocks are still in use? */
    return 0;
}
