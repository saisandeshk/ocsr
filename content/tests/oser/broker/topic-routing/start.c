#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc == 4 && strcmp(argv[1], "serve") == 0) {
        printf("serving\n"); /* at the path argv[2], with the totals in argv[3] */
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "status") == 0) {
        printf("published 0\n"); /* the totals in argv[2] */
        return 0;
    }
    fprintf(stderr, "usage: broker serve PATH NAME | broker status NAME\n");
    return 1;
}
