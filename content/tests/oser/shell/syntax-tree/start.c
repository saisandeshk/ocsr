#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    char *line = NULL;
    size_t room = 0;
    while (getline(&line, &room, stdin) > 0) {
        /* Build the tree of this line, and print it with parentheses or "error". */
    }
    free(line);
    return 0;
}
