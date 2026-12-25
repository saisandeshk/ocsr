The tests call these functions. What is inside a `struct fs` is up to you: they only hold a pointer to one. Inodes and blocks are numbers, and no bytes are stored yet.

```c
enum { NAMES = 32, FILES = 16, BLOCKS = 64 };
enum { FILE_BLOCKS = 8, NAME_LENGTH = 27 };
struct fs;

/* An empty directory. NULL when there is no memory. */
struct fs *fs_new(void);

/* Makes a file with this many blocks and returns its inode number, or -1. */
int fs_create(struct fs *fs, const char *name, int blocks);

/* The inode number behind a name, or -1. */
int fs_find(const struct fs *fs, const char *name);

/* Gives the file called `from` a second name. */
bool fs_link(struct fs *fs, const char *from, const char *to);
bool fs_remove(struct fs *fs, const char *name);

/* How many names an inode has: 0 when it belongs to no file. */
int fs_links(const struct fs *fs, int inode);

/* The data block that holds block n of a file, from 0, or -1. */
int fs_block(const struct fs *fs, int inode, int n);

/* How many of the data blocks belong to a file. */
int fs_used(const struct fs *fs);

void fs_delete(struct fs *fs);
```

- There is room for 32 names, 16 files and 64 data blocks. A file has 0 to 8 blocks, and a name 1 to 27 letters.
- What is not possible returns -1 or false and changes nothing: a name that is there already, one that is not there, no room for a name or a file, too few free blocks.
- Which numbers an inode and its blocks get is up to you. They stay the same as long as the file is there.
- The tests write over the memory a name was in as soon as a function returns.
