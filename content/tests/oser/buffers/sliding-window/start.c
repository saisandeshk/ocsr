#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

/* The first of the spans of this width that hold the most delimiters: where it starts
   and how many it holds. False when there is no span: the line is shorter than the width,
   or the width is zero. */
bool span(const char *line, size_t length, size_t width, char delimiter,
          size_t *start, size_t *count)
{
    (void)line, (void)length, (void)width, (void)delimiter;
    (void)start, (void)count;
    return false;
}

int main(int argc, char **argv)
{
    /* ./span <width> <delimiter> */
    (void)argc, (void)argv;
    return 0;
}
