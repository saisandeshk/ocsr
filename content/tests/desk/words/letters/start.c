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

    /* count[0] is for the letter a, count[25] for z */
    long count[26] = {0};

    int c;
    while ((c = getc(book)) != EOF) {
        /* c is the number of one character.
           Is it a letter, and which box of count is its box? */
    }
    fclose(book);

    /* Which count is the largest? Then a line for each letter. */
    return 0;
}
