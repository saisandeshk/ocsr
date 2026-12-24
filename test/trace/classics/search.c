#include <stdio.h>
#include <string.h>

static int find(const int *a, int n, int x)
{
    int lo = 0, hi = n - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        if (a[mid] == x) return mid;
        if (a[mid] < x) lo = mid + 1; else hi = mid - 1;
    }
    return -1;
}

static void backwards(char *s)
{
    char *p = s, *q = s + strlen(s) - 1;
    while (p < q) {
        char c = *p;
        *p++ = *q;
        *q-- = c;
    }
}

int main(void)
{
    int a[16];
    for (int i = 0; i < 16; i++) a[i] = i * 3;
    int at = find(a, 16, 33);
    char word[] = "stressed";
    backwards(word);
    struct { int items[4]; int top; } stack = { { 5, 6 }, 2 };
    stack.items[stack.top++] = 7;
    printf("%d %s %d\n", at, word, stack.top);
    return 0;
}
