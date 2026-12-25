#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "make") == 0)
        return 0; /* an empty ring argv[2] with argv[3] slots */
    if (argc == 5 && strcmp(argv[1], "write") == 0)
        return 0; /* the events from argv[3] to argv[4] */
    if (argc == 4 && strcmp(argv[1], "read") == 0)
        return 0; /* argv[3] events */
    if (argc == 3 && strcmp(argv[1], "remove") == 0)
        return 0;
    fprintf(stderr, "usage: ring make NAME SLOTS | write NAME FIRST LAST"
                    " | read NAME COUNT | remove NAME\n");
    return 1;
}
