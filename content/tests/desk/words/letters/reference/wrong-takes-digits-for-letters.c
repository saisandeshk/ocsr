/* How often each letter of the alphabet occurs in a book. */
#include <stdio.h>

int main(int argc, char **argv)
{
    const char *name = argc > 1 ? argv[1] : "book.txt";
    FILE *book = fopen(name, "r");
    if (!book) {
        perror(name);
        return 1;
    }

    long count[26] = {0}; /* count[0] is for the letter a, count[25] for z */

    int c;
    while ((c = getc(book)) != EOF) {
        if (c > ' ' && c % 32 >= 1 && c % 32 <= 26)
            count[c % 32 - 1]++;
    }
    fclose(book);

    long most = 0;
    for (int i = 0; i < 26; i++)
        if (count[i] > most)
            most = count[i];
    for (int i = 0; i < 26; i++) {
        printf("%c %6ld |", 'a' + i, count[i]);
        for (long n = most ? count[i] * 50 / most : 0; n > 0; n--)
            putchar('#');
        putchar('\n');
    }
    return 0;
}
