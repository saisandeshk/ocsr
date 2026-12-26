The tests run your program in a folder with a small `book.txt`, and compare what it prints with what it should.

- 26 lines, from a to z: the letter, a blank, its count six places wide, a blank, `|`, and the bar. That is `printf("%c %6ld |", …)` and then the signs.
- The bar has `count * 50 / most` signs `#`, where `most` is the largest of the 26 counts.
- A text without letters, and an empty one, give 26 lines without bars.
- With a name, as in `./letters other.txt`, it reads that file. The line for it is there already.
