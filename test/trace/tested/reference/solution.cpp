// A reader's file without a main of its own use: tests call what is in it, with memory and frames that are not the reader's.
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

struct Ends { int first, last; };

struct Shelf {
    int count;
    std::vector<int> all;
    std::string name;
    Shelf(const char *called)
        : count(0),
          all(), // w:before
          name(called)
    {
        count = 1; // w:made
    }
    void add(int n) {
        all.push_back(n);
        count += n;
    }
};

std::vector<int> many(int n, long *sum) {
    std::vector<int> out;
    for (int i = 0; i < n; i++) {
        out.push_back(i * 10);
        *sum += i; // w:many
    }
    return out;
}

Ends ends(const int *from, int n) {
    Ends e = {from[0], from[n - 1]};
    e.first += 1;
    return e; // w:ends
}

int each(int *all, int n, int (*change)(int)) {
    int total = 0;
    for (int *at = all; at != all + n; at++) {
        *at = change(*at);
        total += *at;
    }
    return total; // w:each
}

char *label(const char *of) {
    char *copy = strdup(of);
    copy[0] = 'L';
    int *made = new int[2];
    made[0] = 7;
    struct Ends *room = (struct Ends *)malloc(sizeof *room);
    room->last = made[0];
    char *more = (char *)realloc(copy, 64);
    strcat(more, "!"); // w:label
    delete[] made;
    free(room);
    return more;
}
