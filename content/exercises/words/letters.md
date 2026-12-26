# Look at every letter

**Platform** — Linux · C17

## Description

Write `letters.c`. It reads the book one character at a time, counts how often each letter of the alphabet occurs, and draws what it found: a line for each letter, with its count and a bar. Capitals and small letters count together. Everything that is not a letter is passed over.

The bar of the most frequent letter has 50 signs. The others are in proportion, `count * 50 / most`, in whole numbers. A book without any letter gives 26 lines without bars.

What you begin with opens the book, reads it to its end and closes it. What to do with each character is up to you.

## Example

The first lines for the whole book:

```console
$ gcc -o letters letters.c
$ ./letters
a   8788 |################################
b   1476 |#####
c   2396 |########
d   4927 |##################
e  13571 |##################################################
```

**Try first** — Draw 26 boxes in a row on paper, for a to z, and put a stroke into the right one for each letter of `Abba`. You found the box of b without looking through the others. How would you tell a machine which box it is, when all it sees of the letter is the number 98?

**Go on** — The file `line.txt` holds one short line. Press the small arrow beside Run, write `line.txt` under Arguments, and record the program with Ctrl+Shift+Enter. Now drag the slider of the time machine from left to right: each letter goes into `c`, and the count in its box goes up. Drag back, and it goes down again.

## Concepts to learn

1. **A loop and a question in C** <!-- use c-loops-conditions-and-printf -->

   C has the same loops and questions as Python and writes them differently. What is asked stands in round brackets, and what belongs together stands in curly ones. `&&` is "and", `||` is "or", and `n++` adds one to `n`. This prints 5, 7 and 9, each with its square:

   ```c
   for (int i = 0; i < 10; i++) {
       if (i > 4 && i % 2 == 1) {
           printf("%d %4d\n", i, i * i);
       }
   }
   ```

   The first line of the loop has three parts: where to begin, how long to go on, and what to do after each round. In `printf`, each `%` holds the place of a value that follows behind the text. `%d` is for an `int`, `%ld` for a `long`, and `%c` shows a number as its character. A 4 in between makes the value four places wide.\
   **Book** — _The C Programming Language_ · §1.3, p. 13\
   **Also** — [printf(3)](https://man7.org/linux/man-pages/man3/printf.3.html)

   <details><summary>Review questions</summary>
   <details><summary>How often does <code>for (int i = 0; i &lt; 26; i++)</code> go round, and what is <code>i</code> the last time?</summary>26 times, and the last time i is 25.</details>
   <details><summary>What does <code>printf("%c", 98)</code> print?</summary>b. The same number with %d prints 98.</details>
   <details><summary>How do you print a sign without going to a new line?</summary><code>printf("#")</code>, or <code>putchar('#')</code>. A new line comes only where you write <code>\n</code>.</details>
   </details>

2. **A character is a small number** <!-- use characters-are-small-integers -->

   In memory there are no letters, only numbers. `'a'` is another way to write 97, `'b'` is 98, and so on without a gap up to `'z'`. So `c - 'a'` says how far a letter is from the a: 0 for a itself, 25 for z.\
   **Book** — _The C Programming Language_ · §1.5, p. 15\
   **Also** — [ascii(7)](https://man7.org/linux/man-pages/man7/ascii.7.html)

   <details><summary>Review questions</summary>
   <details><summary>What is <code>'d' - 'a'</code>?</summary>3: the d is three places after the a.</details>
   <details><summary>How do you turn a capital into its small letter without a table?</summary>Add <code>'a' - 'A'</code>, which is 32. The two alphabets lie that far apart.</details>
   <details><summary>Is <code>'7'</code> the number 7?</summary>No, it is 55. <code>'7' - '0'</code> is 7.</details>
   </details>

3. **An array is a row of boxes with numbers** <!-- use array-index-and-bounds -->

   `long count[26]` is 26 numbers side by side, and `count[3]` is the fourth. The machine works out where it lies and goes there at once, however long the row is. Nobody checks whether that box exists: `count[26]` is whatever lies behind the array, and writing there damages something else.\
   **Book** — _The C Programming Language_ · §1.6, p. 22

   <details><summary>Review questions</summary>
   <details><summary>Which numbers do the boxes of <code>long count[26]</code> have?</summary>0 to 25.</details>
   <details><summary>What does C do when you write to <code>count[26]</code>?</summary>It writes there. The place belongs to something else, and what happens then is undefined.</details>
   <details><summary>Why does <code>= {0}</code> stand behind the array?</summary>Without it the boxes hold whatever was in that memory before.</details>
   <p><strong>Common misconception</strong> “The program stops when an index is too large.” It may, or it goes on with wrong numbers.</p>
   </details>

4. **The end of a file is no character** <!-- use getc-int-and-eof -->

   `getc` gives each character as a number from 0 to 255, and at the end it gives `EOF`, which is negative. That is one value more than fits into a `char`. So its result goes into an `int`.\
   **Book** — _The C Programming Language_ · §1.5.1, p. 16\
   **Also** — [getc(3)](https://man7.org/linux/man-pages/man3/getc.3.html)

   <details><summary>Review questions</summary>
   <details><summary>Why is <code>c</code> an int and not a char?</summary>It has to hold all 256 characters and EOF besides.</details>
   <details><summary>What is the order of things in <code>while ((c = getc(book)) != EOF)</code>?</summary>Read, keep what was read in c, then compare it with EOF.</details>
   </details>

5. **Whole numbers divide without a rest** <!-- use integer-division-order-and-zero -->

   In C, `7 / 2` is 3: what is left over is dropped. So the order matters. `count * 50 / most` is a length, while `count / most * 50` is 0 for all but the largest. And dividing a whole number by zero stops the program.\
   **Book** — _The C Programming Language_ · §2.5, p. 41

   <details><summary>Review questions</summary>
   <details><summary>What is <code>3 / 7 * 50</code> in C?</summary>0. The division comes first, and 3 / 7 is 0.</details>
   <details><summary>When is <code>most</code> zero here?</summary>When the text has no letters. The program must not divide then.</details>
   </details>
