#include <stdio.h>
#include <string.h>

int main(void)
{
    const char *a = "kitten", *b = "sitting";
    int n = strlen(a), m = strlen(b);
    int d[8][8];
    for (int i = 0; i <= n; i++) d[i][0] = i;
    for (int j = 0; j <= m; j++) d[0][j] = j;
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= m; j++) {
            int best = d[i - 1][j - 1] + (a[i - 1] != b[j - 1]);
            if (d[i - 1][j] + 1 < best) best = d[i - 1][j] + 1;
            if (d[i][j - 1] + 1 < best) best = d[i][j - 1] + 1;
            d[i][j] = best;
        }
    printf("distance %d\n", d[n][m]);
    return 0;
}
