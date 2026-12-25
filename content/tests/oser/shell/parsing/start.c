#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum kind { WORD, OPERATOR, END };

int main(void)
{
    char *line = NULL;
    size_t room = 0;
    while (getline(&line, &room, stdin) > 0) {
        /* Take the line apart, and print what it means or "error". */
    }
    free(line);
    return 0;
}
