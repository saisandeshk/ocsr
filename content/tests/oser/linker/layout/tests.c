#include "check.h"
#include "heap.h"

enum { MAX_WORDS = 256, MAX_NAME = 31 };
struct symbol { char name[MAX_NAME + 1]; unsigned offset; };
struct module {
    uint16_t words[MAX_WORDS];
    size_t word_count;
    struct symbol definitions[MAX_WORDS];
    size_t definition_count;
    struct symbol patches[MAX_WORDS];
    size_t patch_count;
};
struct image { uint16_t words[MAX_WORDS]; size_t count; };
bool link_modules(const struct module *modules, size_t count, struct image *to);

/* A module is written { WORDS(0x5000, 0xf000), DEFINES({ "start", 0 }), PATCHES({ "work", 0 }) }. */
#define WORDS(...) .words = { __VA_ARGS__ }, .word_count = sizeof (uint16_t[]){ __VA_ARGS__ } / sizeof (uint16_t)
#define DEFINES(...) .definitions = { __VA_ARGS__ }, .definition_count = sizeof (struct symbol[]){ __VA_ARGS__ } / sizeof (struct symbol)
#define PATCHES(...) .patches = { __VA_ARGS__ }, .patch_count = sizeof (struct symbol[]){ __VA_ARGS__ } / sizeof (struct symbol)

static struct image image;
/* The words of the image, or "refused". The modules are a copy that ends where memory ends. */
static const char *linked(const struct module *modules, size_t count)
{
    static char text[MAX_WORDS * 5 + 1];
    static struct image before;
    struct module *copy = at_the_edge(modules, count * sizeof *modules);
    memset(&image, 0x77, sizeof image);
    before = image;
    bool ok = link_modules(copy, count, &image);
    CHECK(memcmp(copy, modules, count * sizeof *modules) == 0); /* your function changes no module */
    if (!ok) {
        CHECK(memcmp(&image, &before, sizeof image) == 0); /* and no image when it refuses */
        return "refused";
    }
    CHECK(image.count <= MAX_WORDS);
    char *p = text;
    for (size_t i = 0; i < image.count; i++) p += sprintf(p, "%s%04x", i ? " " : "", image.words[i]);
    return text;
}
#define LINKED(...) linked((const struct module[]){ __VA_ARGS__ }, sizeof (struct module[]){ __VA_ARGS__ } / sizeof (struct module))

TEST(the_second_module_begins_behind_the_first)
{
    CHECK_STR(LINKED({ WORDS(0x0000, 0x0000) },
                     { WORDS(0x5400), DEFINES({ "here", 0 }), PATCHES({ "here", 0 }) }), "0000 0000 5402");
}
TEST(one_module_alone)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0x0000, 0xf000), DEFINES({ "end", 2 }), PATCHES({ "end", 0 }) }), "5002 0000 f000");
}
TEST(modules_use_names_of_each_other)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "back", 1 }), PATCHES({ "work", 0 }) },
                     { WORDS(0x0000, 0x1807, 0x5000), DEFINES({ "work", 1 }), PATCHES({ "back", 2 }) }),
              "5003 f000 0000 1807 5001");
}
TEST(their_order_is_the_order_of_the_image)
{
    CHECK_STR(LINKED({ WORDS(0x1807, 0xf000), DEFINES({ "work", 0 }) }, { WORDS(0x1405) },
                     { WORDS(0x5000, 0xf000), PATCHES({ "work", 0 }) }), "1807 f000 1405 5000 f000");
}
TEST(each_base_counts_all_modules_before)
{
    CHECK_STR(LINKED({ WORDS(0x5000), PATCHES({ "c", 0 }) }, { WORDS(0x0000, 0x0000) },
                     { WORDS(0x0000, 0x5400), DEFINES({ "b", 1 }), PATCHES({ "b", 1 }) },
                     { WORDS(0x0000, 0x0000, 0xf000), DEFINES({ "c", 2 }) }), "5007 0000 0000 0000 5404 0000 0000 f000");
}
TEST(only_words_with_a_patch_change)
{
    CHECK_STR(LINKED({ WORDS(0x0000, 0x0000, 0x0000) },
                     { WORDS(0x5c04, 0x5000, 0x1000, 0x3000, 0x5800), DEFINES({ "a", 0 }), PATCHES({ "a", 4 }) }),
              "0000 0000 0000 5c04 5000 1000 3000 5803");
}
TEST(the_register_of_a_jump_stays)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0x5400, 0x5800, 0x5c00, 0xf000), DEFINES({ "end", 4 }),
                       PATCHES({ "end", 0 }, { "end", 1 }, { "end", 2 }, { "end", 3 }) }), "5004 5404 5804 5c04 f000");
}
TEST(patches_can_come_in_any_order)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0x5000, 0xf000), DEFINES({ "b", 2 }, { "a", 1 }), PATCHES({ "b", 1 }, { "a", 0 }) }),
              "5001 5002 f000");
}
TEST(names_are_compared_as_a_whole)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0x0000, 0x0000, 0xf000), DEFINES({ "work2", 1 }, { "Work", 2 }, { "work", 3 }),
                       PATCHES({ "work", 0 }) }), "5003 0000 0000 f000");
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "work2", 1 }), PATCHES({ "work", 0 }) }), "refused");
}
TEST(an_image_can_have_256_words)
{
    static struct module m[2] = { { WORDS(0x5400), .word_count = 255, PATCHES({ "last", 0 }) },
                                  { WORDS(0xf000), DEFINES({ "last", 0 }) } };
    linked(m, 2);
    CHECK_EQ(image.count, 256);
    CHECK_EQ(image.words[0], 0x54ff);
    CHECK_EQ(image.words[254], 0);
    CHECK_EQ(image.words[255], 0xf000);
}
TEST(one_word_more_is_refused)
{
    static struct module m[2] = { { .word_count = 255 }, { WORDS(0x0000) } };
    linked(m, 2);
    CHECK_EQ(image.count, 256);
    m[1].word_count = 2;
    CHECK_STR(linked(m, 2), "refused");
    m[0].word_count = m[1].word_count = 256;
    CHECK_STR(linked(m, 2), "refused");
}
TEST(there_can_be_many_modules)
{
    static struct module m[256];
    for (int i = 0; i < 256; i++) {
        m[i].words[0] = 0x5000;
        m[i].word_count = m[i].definition_count = m[i].patch_count = 1;
        sprintf(m[i].definitions[0].name, "m%d", i);
        sprintf(m[i].patches[0].name, "m%d", 255 - i);
    }
    CHECK(strcmp(linked(m, 256), "refused") != 0);
    for (int i = 0; i < 256; i++) CHECK_EQ(image.words[i], 0x5000 + 255 - i);
}
TEST(a_name_that_nobody_defines_is_refused)
{
    struct module a = { WORDS(0x5000, 0xf000), DEFINES({ "work", 1 }), PATCHES({ "work", 0 }) };
    CHECK_STR(linked(&a, 1), "5001 f000");
    a.definition_count = 0;
    CHECK_STR(linked(&a, 1), "refused");
}
TEST(two_definitions_of_a_name_are_refused_even_if_nobody_uses_it)
{
    CHECK_STR(LINKED({ WORDS(0xf000), DEFINES({ "a", 0 }) }, { WORDS(0xf000), DEFINES({ "b", 0 }) }), "f000 f000");
    CHECK_STR(LINKED({ WORDS(0xf000), DEFINES({ "a", 0 }) }, { WORDS(0xf000), DEFINES({ "a", 0 }) }), "refused");
    CHECK_STR(LINKED({ WORDS(0x0000, 0xf000), DEFINES({ "a", 0 }, { "a", 1 }) }), "refused");
}
TEST(a_definition_behind_its_module_is_refused)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0x0000), DEFINES({ "a", 1 }), PATCHES({ "a", 0 }) }, { WORDS(0xf000) }), "5001 0000 f000");
    CHECK_STR(LINKED({ WORDS(0x5000, 0x0000), DEFINES({ "a", 2 }), PATCHES({ "a", 0 }) }, { WORDS(0xf000) }), "refused");
}
TEST(a_patch_behind_its_module_is_refused)
{
    CHECK_STR(LINKED({ WORDS(0x0000), DEFINES({ "a", 0 }) }, { WORDS(0x5000), PATCHES({ "a", 0 }) }), "0000 5000");
    CHECK_STR(LINKED({ WORDS(0x0000), DEFINES({ "a", 0 }), PATCHES({ "a", 1 }) }, { WORDS(0x5000) }), "refused");
}
TEST(two_patches_on_one_word_are_refused)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "a", 1 }), PATCHES({ "a", 0 }) }), "5001 f000");
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "a", 1 }), PATCHES({ "a", 0 }, { "a", 0 }) }), "refused");
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }, { "a", 0 }) }), "refused");
}
TEST(only_a_jump_with_a_blank_target_can_be_patched)
{
    CHECK_STR(LINKED({ WORDS(0x5000, 0xf000), DEFINES({ "a", 1 }), PATCHES({ "a", 0 }) }), "5001 f000");
    static const uint16_t others[] = { 0x5004, 0x5100, 0x5200, 0x1000, 0x4000, 0x0000, 0xf000, 0xd000, 0x7000 };
    for (int i = 0; i < 9; i++)
        CHECK_STR(LINKED({ WORDS(others[i], 0xf000), DEFINES({ "a", 1 }), PATCHES({ "a", 0 }) }), "refused");
}
