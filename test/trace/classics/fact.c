#include <stdio.h>

static int fact(int n)
{
    if (n < 2)
        return 1;
    int rest = fact(n - 1);
    return n * rest;
}

int main(void)
{
    int answer = fact(5);
    printf("%d\n", answer);
    return 0;
}
