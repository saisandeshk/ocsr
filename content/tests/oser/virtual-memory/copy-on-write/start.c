#include <stdbool.h>
#include <stdio.h>

/* What the first bytes of the four pages are, as text. */
struct views {
    char child[5], parent[5];
};

/* Runs the experiment once. The pages begin with a, b, c and d. The child writes A to page 0
   and C to page 2. False when the system refuses a mapping, a pipe or a child. */
bool observe(bool shared, struct views *v)
{
    (void)shared, (void)v;
    return false;
}

int main(int argc, char **argv)
{
    /* ./cow private|shared */
    (void)argc, (void)argv;
    return 0;
}
