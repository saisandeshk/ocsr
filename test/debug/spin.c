#include <stdio.h>

int main(void)
{
    unsigned long n = 0;
    while (1) {
        n += 3;
        if (n == 2) break;
    }
    printf("%lu\n", n);
    return 0;
}
