#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

/* A search goes past a deleted cell, for the key may stand behind it. It stops at a cell that was never used. */
enum state { NEVER_USED, LIVE, DELETED };

struct cell {
    enum state state;
    int key, slot;
};

struct probe {
    size_t cells;
    struct cell *cell;
};

struct probe *probe_new(size_t cells)
{
    struct probe *p = malloc(sizeof *p);
    if (!p)
        return NULL;
    p->cells = cells;
    p->cell = calloc(cells, sizeof *p->cell);
    if (!p->cell) {
        free(p);
        return NULL;
    }
    return p;
}

/* The cell of this key, or NULL. On the way, the first cell that a new key could have. */
static struct cell *look(const struct probe *p, int key, struct cell **room)
{
    struct cell *open = NULL, *found = NULL;
    for (size_t i = 0; i < p->cells && !found; i++) {
        struct cell *c = &p->cell[((size_t)key + i) % p->cells];
        if (c->state == LIVE) {
            if (c->key == key)
                found = c;
            continue;
        }
        if (!open)
            open = c;
        if (c->state == NEVER_USED || room)
            break;
    }
    if (room)
        *room = open;
    return found;
}

bool probe_put(struct probe *p, int key, int slot)
{
    struct cell *room, *c = look(p, key, &room);
    if (!c)
        c = room;
    if (!c)
        return false;
    *c = (struct cell){ LIVE, key, slot };
    return true;
}

bool probe_find(const struct probe *p, int key, int *slot)
{
    const struct cell *c = look(p, key, NULL);
    if (c)
        *slot = c->slot;
    return c != NULL;
}

bool probe_delete(struct probe *p, int key)
{
    struct cell *c = look(p, key, NULL);
    if (c)
        c->state = DELETED;
    return c != NULL;
}

void probe_free(struct probe *p)
{
    if (!p)
        return;
    free(p->cell);
    free(p);
}

int main(void)
{
    struct probe *p = probe_new(5);
    int slot;
    if (!p)
        return 1;
    probe_put(p, 4, 0);
    probe_put(p, 9, 1);
    probe_put(p, 14, 2);
    probe_delete(p, 4);
    if (probe_find(p, 14, &slot))
        printf("14 is in slot %d\n", slot);
    probe_free(p);
    return 0;
}
