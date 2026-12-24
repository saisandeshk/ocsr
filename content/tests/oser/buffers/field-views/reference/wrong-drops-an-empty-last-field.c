#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct view {
    const char *start;
    size_t length;
};

/* Makes room for one more element when all of the capacity is used. The array moves, or stays as it is. */
static bool make_room(void *array, size_t used, size_t *capacity, size_t element)
{
    void *old, *new;
    if (used < *capacity)
        return true;
    size_t more = *capacity ? *capacity * 2 : 8;
    if (*capacity > SIZE_MAX / 2 || more > SIZE_MAX / element)
        return false;
    memcpy(&old, array, sizeof old);
    new = realloc(old, more * element);
    if (!new)
        return false;
    memcpy(array, &new, sizeof new);
    *capacity = more;
    return true;
}

struct view *split(const char *line, size_t length, size_t *count)
{
    struct view *views = NULL;
    size_t used = 0, capacity = 0;
    const char *end = line + length;
    for (;;) {
        const char *comma = memchr(line, ',', (size_t)(end - line));
        if (!make_room(&views, used, &capacity, sizeof *views)) {
            free(views);
            return NULL;
        }
        views[used++] = (struct view){ line, (size_t)((comma ? comma : end) - line) };
        if (!comma)
            break;
        line = comma + 1;
        if (line == end)
            break;
    }
    *count = used;
    return views;
}

int main(void)
{
    char *line = NULL;
    size_t length = 0, capacity = 0, count;
    int c;
    while ((c = getchar()) != EOF && c != '\n') {
        if (!make_room(&line, length, &capacity, 1)) {
            free(line);
            return 1;
        }
        line[length++] = (char)c;
    }
    struct view *views = split(line ? line : "", length, &count);
    if (!views) {
        free(line);
        return 1;
    }
    for (size_t i = 0; i < count; i++)
        printf(i ? " %zu" : "%zu", views[i].length);
    putchar('\n');
    free(views);
    free(line);
    return 0;
}
