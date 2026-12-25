static int kept = 40;
static inline int from_header(int n)
{
    static int before = 1;
    int now = before * n + kept;
    before = now;
    return now;
}
