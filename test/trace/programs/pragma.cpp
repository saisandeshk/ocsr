// What people put on top of their contest programs: optimised code in a build that is not.
#pragma GCC optimize("O3,unroll-loops")
#include <algorithm>
#include <cstdio>
#include <numeric>
#include <vector>
struct Edge { int to; long cost; };
static long total;
static long weigh(const std::vector<Edge> &all, int skip)
{
    long sum = 0;
    for (const Edge &e : all) {
        if (e.to == skip) continue;
        sum += e.cost * 2;
    }
    total += sum;
    return sum;
}
static int depth(int n, int seen)
{
    int here = seen + n % 3;
    if (n <= 1) return here;
    int left = depth(n / 2, here);
    int right = depth(n - n / 2, here + 1);
    return std::max(left, right) + 1;
}
__attribute__((noinline)) static double mix(double a, int b, Edge e)
{
    double scaled = a * b;
    int half = b / 2;
    if (half > 1) scaled += e.cost;
    return scaled + half;
}
int main()
{
    std::vector<Edge> edges;
    for (int i = 0; i < 6; i++) edges.push_back({i, i * 10L});
    long best = weigh(edges, 3);
    std::vector<int> order(edges.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](int a, int b) { return edges[a].cost > edges[b].cost; });
    int row[8];
    for (int i = 0; i < 8; i++) row[i] = i * i;
    int deep = depth(9, row[2]);
    double d = mix(1.5, deep, edges[1]);
    printf("%ld %d %d %.2f %ld\n", best, order[0], deep, d, total);
    return 0;
}
