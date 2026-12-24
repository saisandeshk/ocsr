#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

/* Writes the lengths of the first `room` fields. Returns how many fields there are,
   which can be more. */
size_t field_lengths(const char *line, size_t length, size_t *lengths, size_t room)
{
    (void)line, (void)length, (void)lengths, (void)room;
    return 0;
}

int main(int argc, char **argv)
{
    /* ./dlopen <library> <function> <line> */
    (void)argc, (void)argv;
    return 0;
}
