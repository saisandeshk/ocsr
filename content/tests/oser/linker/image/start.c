#include <stdio.h>

int main(int argc, char **argv)
{
    if (argc < 2) {
        fputs("usage: image FILE...\n", stderr);
        return 1;
    }
    for (int i = 1; i < argc; i++)
        printf("module %s 0\n", argv[i]);
    return 0;
}
