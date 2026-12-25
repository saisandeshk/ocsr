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
int assemble(const char *text, struct module *to);

/* What a module holds: "5400 f000, start=0, (0,start)" */
static const char *shown(const struct module *m)
{
    static char text[20000];
    char *p = text;
    CHECK(m->word_count <= MAX_WORDS && m->definition_count <= MAX_WORDS && m->patch_count <= MAX_WORDS);
    for (size_t i = 0; i < m->word_count; i++) p += sprintf(p, "%s%04x", i ? " " : "", m->words[i]);
    for (size_t i = 0; i < m->definition_count; i++)
        p += sprintf(p, ", %.32s=%u", m->definitions[i].name, m->definitions[i].offset);
    for (size_t i = 0; i < m->patch_count; i++)
        p += sprintf(p, ", (%u,%.32s)", m->patches[i].offset, m->patches[i].name);
    return text;
}
/* What a text becomes, or "error 3". The text ends where memory ends, and the module is full of something else before. */
static const char *made(const char *text)
{
    static struct module m;
    static char error[30];
    memset(&m, 0xA5, sizeof m);
    int line = assemble(at_the_edge(text, strlen(text) + 1), &m);
    snprintf(error, sizeof error, "error %d", line);
    return line ? error : shown(&m);
}

TEST(words_definitions_and_patches)
{
    CHECK_STR(made("start:\nJZ r1 start\nJZ r2 next\nJZ r3 4\n"), "5400 5800 5c04, start=0, (0,start), (1,next)");
}
TEST(a_module_may_have_no_names)
{
    CHECK_STR(made("LDI r0 3\nADD r0 r0\nST r0 9\nHALT\n"), "1003 2000 4009 f000");
}
TEST(a_definition_is_the_offset_of_the_next_instruction)
{
    CHECK_STR(made("NOP\na:\nNOP\nNOP\nb:\nc:\nHALT\n"), "0000 0000 0000 f000, a=1, b=3, c=3");
}
TEST(a_known_name_needs_a_patch_as_well)
{
    CHECK_STR(made("NOP\nNOP\nback:\nJZ r1 back\nJZ r0 on\non:\nHALT\n"),
              "0000 0000 5400 5000 f000, back=2, on=4, (2,back), (3,on)");
}
TEST(a_number_needs_none)
{
    CHECK_STR(made("JZ r0 0\nJZ r1 255\nHALT\n"), "5000 54ff f000");
}
TEST(each_use_of_a_name_is_a_patch)
{
    CHECK_STR(made("JZ r0 far\nNOP\nJZ r3 far\n"), "5000 0000 5c00, (0,far), (2,far)");
}
TEST(blank_lines_and_white_space_change_nothing)
{
    CHECK_STR(made("\n\n  start:\t\n \t\nJZ   r1\tstart  \n\n"), "5400, start=0, (0,start)");
}
TEST(the_last_line_may_have_no_line_break)
{
    CHECK_STR(made("JZ r0 end\nend:\nHALT"), "5000 f000, end=1, (0,end)");
}
TEST(names_have_up_to_31_characters)
{
    CHECK_STR(made("abcdefghijklmnopqrstuvwxyz12345:\nJZ r0 abcdefghijklmnopqrstuvwxyz12345\n"),
              "5000, abcdefghijklmnopqrstuvwxyz12345=0, (0,abcdefghijklmnopqrstuvwxyz12345)");
    CHECK_STR(made("NOP\nabcdefghijklmnopqrstuvwxyz123456:\nHALT\n"), "error 2");
    CHECK_STR(made("NOP\nNOP\nJZ r0 abcdefghijklmnopqrstuvwxyz123456\n"), "error 3");
}
TEST(a_module_has_up_to_256_words)
{
    static char text[257 * 10 + 1], want[256 * 14];
    char *t = text, *w = want;
    for (int i = 0; i < 256; i++) t += sprintf(t, "JZ r0 a\n"), w += sprintf(w, "%s5000", i ? " " : "");
    for (int i = 0; i < 256; i++) w += sprintf(w, ", (%d,a)", i);
    CHECK_STR(made(text), want);
    strcpy(t, "HALT\n");
    CHECK_STR(made(text), "error 257");
}
TEST(the_same_struct_can_be_used_again)
{
    static struct module m;
    CHECK_EQ(assemble("a:\nJZ r0 b\nb:\nHALT\n", &m), 0);
    CHECK_EQ(assemble("NOP\na:\nHALT\n", &m), 0);
    CHECK_STR(shown(&m), "0000 f000, a=1");
}
TEST(a_name_that_exists_already_is_a_mistake)
{
    CHECK_STR(made("a:\nNOP\nb:\nNOP\n\na:\nHALT\n"), "error 6");
}
TEST(a_label_with_nothing_behind_it_is_a_mistake)
{
    CHECK_STR(made("a:\nHALT\n\nb:\n\n"), "error 4");
}
TEST(a_line_that_is_wrong_has_a_number)
{
    CHECK_STR(made("NOP\n\nLDI r0 256\nHALT\n"), "error 3");
    CHECK_STR(made("NOP\nend: HALT\n"), "error 2");
    CHECK_STR(made("NOP\n1a:\nHALT\n"), "error 2");
    CHECK_STR(made("a:\nLD r1 a\nHALT\n"), "error 2");
    CHECK_STR(made("NOP\nNOP\nJZ r0 my_label\nHALT\n"), "error 3");
    CHECK_STR(made("NOP\nNOP\nNOP\nJZ r0\nHALT\n"), "error 4");
}
TEST(a_module_without_words_is_a_mistake)
{
    static struct module m;
    CHECK_EQ(assemble("HALT\n", &m), 0);
    CHECK(assemble("", &m) != 0);
    CHECK(assemble("\n \n\n", &m) != 0);
}
