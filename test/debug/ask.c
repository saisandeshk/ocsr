#include <stdio.h>

int main(void)
{
    int a = 0, b = 0;
    printf("Two numbers: ");
    fflush(stdout);
    if (scanf("%d %d", &a, &b) != 2)
        return 1;
    printf("sum %d\n", a + b);
    return 0;
}
