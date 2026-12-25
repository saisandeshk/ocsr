#include "check.h"
#include "heap.h"
#include <stddef.h>

struct symbol { const char *name; size_t offset; };
struct module { const uint16_t *words; size_t count; const struct symbol *definitions; size_t definition_count; const struct symbol *patches; size_t patch_count; };
enum link_result { LINKED, TOO_LARGE, BAD_OFFSET, DUPLICATE, UNRESOLVED, BAD_PATCH };
enum link_result link_modules(const struct module *modules, size_t count, uint16_t image[256], size_t *size);

static uint16_t *image; static size_t size; static const char *result;
/* Links into a new image. A write behind its last word is a crash. */
static void do_link(const struct module *modules, size_t count)
{
    static const char *const names[] = { "LINKED", "TOO_LARGE", "BAD_OFFSET", "DUPLICATE", "UNRESOLVED", "BAD_PATCH" };
    uint16_t before[256]; memset(before, 0xee, sizeof before); image = (uint16_t *)at_the_edge(before, sizeof before); size = 777;
    unsigned r = link_modules(modules, count, image, &size); result = r < 6 ? names[r] : "something else";
}
static const char *words(void)
{
    static char text[256 * 5 + 1]; char *t = text; *t = 0; for (size_t i = 0; i < size && i < 256; i++) t += sprintf(t, i ? " %04x" : "%04x", image[i]); return text;
}
#define WORDS(...) .words = (const uint16_t[]){ __VA_ARGS__ }, .count = sizeof (const uint16_t[]){ __VA_ARGS__ } / 2
#define DEFINES(...) .definitions = (const struct symbol[]){ __VA_ARGS__ }, .definition_count = sizeof (const struct symbol[]){ __VA_ARGS__ } / sizeof(struct symbol)
#define PATCHES(...) .patches = (const struct symbol[]){ __VA_ARGS__ }, .patch_count = sizeof (const struct symbol[]){ __VA_ARGS__ } / sizeof(struct symbol)
#define LINK(...) do_link((const struct module[]){ __VA_ARGS__ }, sizeof (const struct module[]){ __VA_ARGS__ } / sizeof(struct module))
/* These modules become this image. */
#define LINKS(want, ...) do { LINK(__VA_ARGS__); CHECK_STR(result, "LINKED"); CHECK_STR(words(), want); } while (0)
/* These modules have this error, and nothing was written. */
#define FAILS(want, ...) do { LINK(__VA_ARGS__); CHECK_STR(result, want); CHECK_EQ(size, 777); for (size_t i = 0; i < 256; i++) CHECK_EQ(image[i], 0xeeee); } while (0)

TEST(one_module_stays_as_it_is)
{
    LINKS("1003 5407 f000", { WORDS(0x1003, 0x5407, 0xf000) });
}
TEST(modules_lie_one_behind_the_other)
{
    LINKS("1001 1002 1003 1004", { WORDS(0x1001) }, { WORDS(0x1002, 0x1003) }, { WORDS(0x1004) });
}
TEST(a_jump_to_a_label_of_its_own_module_moves_with_it)
{
    LINKS("0000 0000 5402", { WORDS(0, 0) }, { WORDS(0x5400), DEFINES({ "here", 0 }), PATCHES({ "here", 0 }) });
}
TEST(a_jump_into_a_later_module)
{
    LINKS("5002 f000 1807 4809 f000", { WORDS(0x5000, 0xf000), PATCHES({ "work", 0 }) }, { WORDS(0x1807, 0x4809, 0xf000), DEFINES({ "work", 0 }) });
}
TEST(a_jump_into_an_earlier_module)
{
    LINKS("0000 0000 f000 0000 5c02", { WORDS(0, 0, 0xf000), DEFINES({ "end", 2 }) }, { WORDS(0, 0x5c00), PATCHES({ "end", 1 }) });
}
TEST(numbers_in_other_words_stay)
{
    LINKS("0000 5404 3001 5400 5004", { WORDS(0) }, { WORDS(0x5404, 0x3001, 0x5400, 0x5000), DEFINES({ "a", 3 }), PATCHES({ "a", 3 }) });
}
TEST(each_module_has_its_own_patches)
{
    LINKS("5003 5404 5801 0000 0000 0000 5c04", { WORDS(0x5000, 0x5400), DEFINES({ "a", 1 }), PATCHES({ "c", 1 }, { "b", 0 }) }, { WORDS(0x5800, 0), DEFINES({ "b", 1 }), PATCHES({ "a", 0 }) },
          { WORDS(0, 0, 0x5c00), DEFINES({ "c", 0 }), PATCHES({ "c", 2 }) });
}
TEST(two_names_can_mean_one_word)
{
    LINKS("5002 5002 0000", { WORDS(0x5000, 0x5000, 0), DEFINES({ "a", 2 }, { "b", 2 }), PATCHES({ "a", 0 }, { "b", 1 }) });
}
TEST(names_are_compared_to_their_end)
{
    char here[] = "here"; LINKS("5002 0000 0000 0000", { WORDS(0x5000, 0, 0, 0), DEFINES({ "her", 1 }, { "here", 2 }, { "Here", 3 }), PATCHES({ here, 0 }) });
    FAILS("UNRESOLVED", { WORDS(0x5000, 0), DEFINES({ "hereto", 1 }), PATCHES({ here, 0 }) });
}
TEST(an_image_of_256_words_fits)
{
    uint16_t nops[254] = { 0 }; LINK({ WORDS(0x5000), PATCHES({ "last", 0 }) }, { .words = nops, .count = 254 }, { WORDS(0xf000), DEFINES({ "last", 0 }) });
    CHECK_STR(result, "LINKED"); CHECK_EQ(size, 256); CHECK_EQ(image[0], 0x50ff); CHECK_EQ(image[255], 0xf000);
}
TEST(an_image_of_257_words_is_too_large)
{
    uint16_t nops[257] = { 0 }; FAILS("TOO_LARGE", { .words = nops, .count = 256 }, { WORDS(0xf000) }); FAILS("TOO_LARGE", { .words = nops, .count = 257 }); FAILS("TOO_LARGE", { WORDS(0) }, { .words = nops, .count = 256 });
}
TEST(the_size_of_very_many_modules_does_not_wrap)
{
    static uint16_t nops[256]; static struct module many[257]; for (int i = 0; i < 257; i++) many[i] = (struct module){ .words = nops, .count = i < 256 ? 256 : 1 };
    for (size_t count = 256; count <= 257; count++) { do_link(many, count); CHECK_STR(result, "TOO_LARGE"); CHECK_EQ(size, 777); CHECK_EQ(image[0], 0xeeee); }
}
TEST(a_definition_outside_of_its_module)
{
    FAILS("BAD_OFFSET", { WORDS(0, 0), DEFINES({ "a", 2 }) }, { WORDS(0, 0) }); FAILS("BAD_OFFSET", { WORDS(0, 0) }, { WORDS(0, 0), DEFINES({ "a", 3 }) }); FAILS("BAD_OFFSET", { WORDS(0, 0), DEFINES({ "a", SIZE_MAX }) }, { WORDS(0) });
}
TEST(a_patch_outside_of_its_module)
{
    FAILS("BAD_OFFSET", { WORDS(0), DEFINES({ "a", 0 }), PATCHES({ "a", 1 }) }, { WORDS(0x5000) }); FAILS("BAD_OFFSET", { WORDS(0x5000) }, { WORDS(0), DEFINES({ "a", 0 }), PATCHES({ "a", SIZE_MAX }) });
}
TEST(a_name_that_is_defined_twice)
{
    FAILS("DUPLICATE", { WORDS(0), DEFINES({ "a", 0 }) }, { WORDS(0), DEFINES({ "b", 0 }, { "a", 0 }) }); FAILS("DUPLICATE", { WORDS(0, 0), DEFINES({ "a", 0 }, { "a", 1 }) });
}
TEST(two_definitions_of_the_same_place_are_two)
{
    FAILS("DUPLICATE", { WORDS(0x5000), DEFINES({ "a", 0 }, { "a", 0 }), PATCHES({ "a", 0 }) });
}
TEST(a_name_that_nobody_defines)
{
    FAILS("UNRESOLVED", { WORDS(0x5000), PATCHES({ "a", 0 }) }); FAILS("UNRESOLVED", { WORDS(0x5000, 0x5000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }, { "b", 1 }) }, { WORDS(0), DEFINES({ "c", 0 }) });
}
TEST(only_a_jump_can_be_patched)
{
    FAILS("BAD_PATCH", { WORDS(0x1000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) }); FAILS("BAD_PATCH", { WORDS(0x4400), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) }); FAILS("BAD_PATCH", { WORDS(0x5000, 0xf000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }, { "a", 1 }) });
}
TEST(the_low_byte_of_a_patched_jump_has_to_be_blank)
{
    FAILS("BAD_PATCH", { WORDS(0x5004), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) }); FAILS("BAD_PATCH", { WORDS(0x5100), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) });
}
TEST(two_patches_for_one_word)
{
    FAILS("BAD_PATCH", { WORDS(0x5000, 0), DEFINES({ "a", 0 }, { "b", 1 }), PATCHES({ "b", 0 }, { "a", 0 }) });
}
TEST(two_patches_for_one_word_also_when_the_first_writes_a_zero)
{
    FAILS("BAD_PATCH", { WORDS(0x5000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }, { "a", 0 }) });
}
TEST(the_same_offset_in_two_modules_is_no_double_patch)
{
    LINKS("5001 5001", { WORDS(0x5000), PATCHES({ "a", 0 }) }, { WORDS(0x5000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) });
}
TEST(the_modules_of_the_caller_stay_as_they_are)
{
    uint16_t own[] = { 0x5000, 0xf000 }; struct symbol definitions[] = { { "a", 1 } }, patches[] = { { "a", 0 } }; struct module m[] = { { own, 2, definitions, 1, patches, 1 }, { WORDS(0) } };
    for (int i = 0; i < 2; i++) { do_link(m, 2); CHECK_STR(result, "LINKED"); CHECK_STR(words(), "5001 f000 0000"); }
    CHECK_EQ(own[0], 0x5000); CHECK_EQ(definitions[0].offset, 1); CHECK_EQ(patches[0].offset, 0); CHECK_EQ(m[0].count, 2);
}
TEST(nothing_behind_the_last_word_is_touched)
{
    LINKS("0001 0002", { WORDS(1, 2) }); for (int i = 2; i < 256; i++) CHECK_EQ(image[i], 0xeeee);
}
TEST(all_memory_is_given_back)
{
    long before = heap.held; LINK({ WORDS(0x5000), DEFINES({ "a", 0 }), PATCHES({ "a", 0 }) }); CHECK_STR(result, "LINKED"); LINK({ WORDS(0x5000), PATCHES({ "a", 0 }) }); CHECK_EQ(heap.held, before);
}
