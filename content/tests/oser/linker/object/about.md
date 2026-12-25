The tests call one function:

```c
enum { MAX_WORDS = 256, MAX_NAME = 31 };

struct symbol {
    char name[MAX_NAME + 1];
    unsigned offset; /* of a word in its module */
};

struct module {
    uint16_t words[MAX_WORDS];
    size_t word_count;
    struct symbol definitions[MAX_WORDS]; /* in the order of the text */
    size_t definition_count;
    struct symbol patches[MAX_WORDS]; /* in the order of the words */
    size_t patch_count;
};

/* Translates a whole text. Returns 0, or the number of the first line
   that is wrong, counted from 1. */
int assemble(const char *text, struct module *to);
```

- The numbers of the lines are those of the step before. A name with more than 31 characters is a mistake too.
- For a text without any instruction it returns something other than 0.
- What is in the module when a line is wrong does not matter. Neither does what was in it before.
- The tests define at most 256 names in a module.

The next steps use this file too, so keep `main` in another one.
