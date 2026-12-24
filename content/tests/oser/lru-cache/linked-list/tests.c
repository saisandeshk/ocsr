#include "check.h"
#include "heap.h"

struct playlist; struct track;
struct playlist *playlist_new(void);
void playlist_free(struct playlist *p);
struct track *track_new(const char *title);
const char *track_title(const struct track *t);
void track_free(struct track *t);
void playlist_add(struct playlist *p, struct track *t);
void playlist_remove(struct playlist *p, struct track *t);
void playlist_to_front(struct playlist *p, struct track *t);
struct track *playlist_take(struct playlist *p, const char *title);
struct track *playlist_first(const struct playlist *p);
struct track *playlist_last(const struct playlist *p);
struct track *playlist_next(const struct playlist *p, const struct track *t);
struct track *playlist_previous(const struct playlist *p, const struct track *t);

/* The titles in order, from the first track to the last or the other way: "A B C". A list that goes round in circles is cut off. */
static const char *forward(const struct playlist *p)
{
    static char text[256]; int n = 0; text[0] = 0;
    for (struct track *t = playlist_first(p); t && n < 20; t = playlist_next(p, t), n++) { if (n) strcat(text, " "); strcat(text, track_title(t)); }
    return text;
}
static const char *backward(const struct playlist *p)
{
    static char text[256]; int n = 0; text[0] = 0;
    for (struct track *t = playlist_last(p); t && n < 20; t = playlist_previous(p, t), n++) { if (n) strcat(text, " "); strcat(text, track_title(t)); }
    return text;
}

static struct playlist *p; static struct track *a, *b, *c;
static void make_abc(void)
{
    p = playlist_new(); a = track_new("A"); b = track_new("B"); c = track_new("C");
    CHECK(p != NULL && a != NULL && b != NULL && c != NULL);
    playlist_add(p, a); playlist_add(p, b); playlist_add(p, c);
}

TEST(tracks_stay_in_the_order_they_are_added)
{
    make_abc();
    CHECK_STR(forward(p), "A B C");
    CHECK_EQ(playlist_first(p), a);
    CHECK_EQ(playlist_next(p, a), b);
}
TEST(the_list_can_be_walked_from_the_back)
{
    make_abc();
    CHECK_STR(backward(p), "C B A");
    CHECK_EQ(playlist_last(p), c);
}
TEST(an_empty_playlist_has_no_ends)
{
    p = playlist_new();
    CHECK(p != NULL);
    CHECK_EQ(playlist_first(p), NULL);
    CHECK_EQ(playlist_last(p), NULL);
    playlist_add(p, track_new("A"));
    CHECK_STR(forward(p), "A"); CHECK_STR(backward(p), "A");
}
TEST(a_track_keeps_a_copy_of_its_title)
{
    char title[] = "Blue"; struct track *t = track_new(title);
    CHECK(t != NULL);
    strcpy(title, "Red");
    CHECK_STR(track_title(t), "Blue");
    track_free(t);
}
TEST(the_last_track_moves_to_the_front)
{
    make_abc(); playlist_to_front(p, c);
    CHECK_STR(forward(p), "C A B");
    CHECK_STR(backward(p), "B A C");
}
TEST(a_track_in_the_middle_moves_to_the_front)
{
    make_abc(); playlist_to_front(p, b);
    CHECK_STR(forward(p), "B A C");
    CHECK_STR(backward(p), "C A B");
}
TEST(the_first_track_can_be_moved_to_the_front)
{
    make_abc(); playlist_to_front(p, a);
    CHECK_STR(forward(p), "A B C");
    CHECK_STR(backward(p), "C B A");
}
TEST(the_only_track_can_be_moved_to_the_front)
{
    p = playlist_new(); a = track_new("A"); playlist_add(p, a); playlist_to_front(p, a);
    CHECK_STR(forward(p), "A");
    CHECK_STR(backward(p), "A");
}
TEST(removing_the_middle_joins_its_neighbors)
{
    make_abc(); playlist_remove(p, b);
    CHECK_STR(forward(p), "A C");
    CHECK_STR(backward(p), "C A");
}
TEST(removing_the_first_track)
{
    make_abc(); playlist_remove(p, a);
    CHECK_STR(forward(p), "B C");
    CHECK_STR(backward(p), "C B");
}
TEST(removing_the_last_track)
{
    make_abc(); playlist_remove(p, c);
    CHECK_STR(forward(p), "A B");
    CHECK_STR(backward(p), "B A");
}
TEST(removing_the_only_track_leaves_an_empty_playlist)
{
    p = playlist_new(); a = track_new("A"); playlist_add(p, a); playlist_remove(p, a);
    CHECK_EQ(playlist_first(p), NULL);
    CHECK_EQ(playlist_last(p), NULL);
    playlist_add(p, track_new("B"));
    CHECK_STR(forward(p), "B"); CHECK_STR(backward(p), "B");
}
TEST(a_removed_track_is_still_a_track)
{
    make_abc(); struct playlist *other = playlist_new(); playlist_remove(p, b);
    CHECK_STR(track_title(b), "B");
    playlist_add(other, b);
    CHECK_STR(forward(other), "B");
    playlist_remove(other, b); playlist_add(p, b);
    CHECK_STR(forward(p), "A C B");
    CHECK_STR(backward(p), "B C A");
    CHECK_EQ(playlist_first(other), NULL);
}
TEST(take_finds_a_track_by_its_title)
{
    make_abc();
    CHECK_EQ(playlist_take(p, "B"), b); CHECK_STR(forward(p), "A C");
    CHECK_EQ(playlist_take(p, "A"), a); CHECK_STR(forward(p), "C"); CHECK_STR(backward(p), "C");
}
TEST(take_removes_only_the_first_of_two_alike)
{
    make_abc(); struct track *second = track_new("B"); playlist_add(p, second);
    CHECK_EQ(playlist_take(p, "B"), b);
    CHECK_STR(forward(p), "A C B");
    CHECK_EQ(playlist_last(p), second);
}
TEST(take_finds_nothing_when_no_title_is_equal)
{
    make_abc();
    CHECK_EQ(playlist_take(p, "D"), NULL);
    CHECK_EQ(playlist_take(p, ""), NULL);
    CHECK_STR(forward(p), "A B C");
    CHECK_EQ(playlist_take(playlist_new(), "A"), NULL);
}
TEST(changing_the_order_takes_no_memory)
{
    make_abc(); struct track *d = track_new("D"); long taken = heap.taken;
    playlist_add(p, d); playlist_to_front(p, c); playlist_remove(p, a); playlist_add(p, a); playlist_take(p, "B");
    CHECK_EQ(heap.taken, taken);
    CHECK_STR(forward(p), "C D A");
}
TEST(everything_can_be_released)
{
    long before = heap.held; make_abc(); playlist_remove(p, b);
    playlist_free(p);
    CHECK_STR(track_title(a), "A"); /* the tracks are not the playlist's to free */
    track_free(a); track_free(b); track_free(c);
    CHECK_EQ(heap.held, before);
}
