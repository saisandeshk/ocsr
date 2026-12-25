#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "listen") == 0) {
        printf("listening\n"); /* at the path argv[2] */
        return 0;
    }
    if (argc > 3 && strcmp(argv[1], "send") == 0)
        return 0; /* the words from argv[3] on, to the path argv[2] */
    fprintf(stderr, "usage: talk listen PATH | talk send PATH MESSAGE...\n");
    return 1;
}
