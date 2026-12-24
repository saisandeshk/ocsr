#include <stdio.h>
#include <string.h>

struct person { char *name; int age; };

static size_t length(struct person *p)
{
    return strlen(p->name);
}

int main(void)
{
    struct person p = { NULL, 30 };
    printf("measuring\n");
    size_t n = length(&p);
    printf("%zu\n", n);
    return 0;
}
