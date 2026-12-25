#include <stdio.h>

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: record write NAME REVISION STATUS | read NAME | remove NAME\n");
        return 1;
    }
    /* argv[1] says what to do with the shared memory object argv[2]. */
    fprintf(stderr, "record: cannot %s %s yet\n", argv[1], argv[2]);
    return 0;
}
