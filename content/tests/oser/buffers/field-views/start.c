#include <stdio.h>
#include <stdlib.h>

struct view {
    const char *start;
    size_t length;
};

/* The fields of a line: an array of *count views that the caller frees.
   NULL when there is no memory. */
struct view *split(const char *line, size_t length, size_t *count)
{
    (void)line, (void)length;
    *count = 0;
    return NULL;
}

int main(void)
{
    /* Read one line and print the length of each field. */
    return 0;
}
