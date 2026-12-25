// The library's containers while they grow, shrink, wrap around and are taken apart, and the small types of newer C++.
#include <algorithm>
#include <any>
#include <array>
#include <atomic>
#include <bitset>
#include <chrono>
#include <complex>
#include <deque>
#include <expected>
#include <forward_list>
#include <functional>
#include <generator>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <optional>
#include <queue>
#include <set>
#include <span>
#include <sstream>
#include <stack>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <variant>
#include <vector>

struct Point { int x = 0, y = 0; auto operator<=>(const Point &) const = default; };
struct Hash { size_t operator()(const Point &p) const { return p.x * 31 + p.y; } };

static int sequences()
{
    std::vector<int> v;
    for (int i = 0; i < 9; i++) v.push_back(i * i);
    v.erase(v.begin() + 2);
    v.insert(v.begin(), {7, 8});
    v.resize(5);
    v.shrink_to_fit();
    std::vector<bool> bits(70);
    bits[3] = bits[69] = true;
    std::vector<std::vector<char>> board(3, std::vector<char>(3, '.'));
    board[1][2] = 'X';
    std::deque<long> d;
    for (int i = 0; i < 70; i++) {
        d.push_back(i);
        if (i % 3) d.pop_front();
    }
    d.push_front(-1);
    std::list<std::string> names{"b", "a"};
    names.push_front("a name that is too long for the object");
    names.sort();
    names.reverse();
    names.pop_back();
    std::forward_list<Point> points{{1, 2}, {3, 4}};
    points.push_front({0, 9});
    points.remove(Point{1, 2});
    std::array<double, 4> four{1.5, 2.5};
    std::span<double> middle = std::span(four).subspan(1, 2);
    middle[0] = -0.25;
    return v[0] + (int)d.size() + (int)names.size() + bits[3] + board[1][2] + (int)middle[1];
}

static int associative()
{
    std::map<std::string, std::vector<int>> index;
    for (std::string word : {"the", "cat", "the", "dog", "a cat that has a long name"}) index[word].push_back((int)index.size());
    index.erase("cat");
    std::set<Point> seen;
    for (int i = 0; i < 6; i++) seen.insert({i % 3, i % 2});
    std::unordered_map<int, long> memo;
    for (int i = 0; i < 20; i++) memo[i * 7] = i;
    memo.erase(14);
    std::unordered_set<Point, Hash> cells{{1, 1}, {2, 2}};
    cells.insert({3, 3});
    std::multiset<int, std::greater<>> down{3, 1, 3, 2};
    down.erase(down.find(3));
    auto it = memo.find(21);
    int found = it != memo.end() ? (int)it->second : -1;
    std::map<int, std::map<int, char>> nested;
    nested[1][2] = 'x';
    nested[1][1] = 'y';
    nested[0];
    return (int)index.size() + (int)seen.size() + found + (int)cells.size() + *down.begin() + (int)nested.size();
}

static int adapters()
{
    std::stack<int> s;
    s.push(1), s.push(2), s.pop();
    std::queue<std::string> q;
    q.push("first"), q.push("second"), q.pop();
    std::priority_queue<std::pair<int, char>> heap;
    heap.push({2, 'b'}), heap.push({5, 'e'}), heap.push({3, 'c'}), heap.pop();
    std::bitset<12> mask(0b1010);
    mask.flip(0);
    return s.top() + (int)q.front().size() + heap.top().first + (int)mask.count();
}

struct Node { int value; std::unique_ptr<Node> next; };
struct Tree { int key; std::shared_ptr<Tree> left, right; std::weak_ptr<Tree> up; };

static int owners()
{
    std::unique_ptr<Node> head;
    for (int i = 0; i < 3; i++) head = std::make_unique<Node>(Node{i, std::move(head)});
    std::unique_ptr<int[]> raw(new int[3]{4, 5, 6});
    auto root = std::make_shared<Tree>(Tree{5, nullptr, nullptr, {}});
    root->left = std::make_shared<Tree>(Tree{2, nullptr, nullptr, root});
    std::weak_ptr<Tree> watch = root->left;
    long uses = root.use_count();
    root->left.reset();
    bool gone = watch.expired();
    std::shared_ptr<int> part(root, &root->key);
    return head->next->value + raw[1] + (int)uses + gone + *part;
}

using Shape = std::variant<std::monostate, int, std::string, Point>;
static std::expected<int, std::string> parse(const std::string &text)
{
    if (text.empty()) return std::unexpected("nothing to read");
    return std::stoi(text);
}
static int small_types()
{
    std::optional<Point> maybe;
    maybe = Point{3, 4};
    std::optional<std::string> none, some = "text";
    maybe.reset();
    Shape shape;
    shape = 5;
    shape = std::string("a circle");
    shape = Point{1, 2};
    std::tuple<int, std::string, double> row{1, "two", 3.5};
    std::pair<const char *, Point> named{"origin", {}};
    auto good = parse("42"), bad = parse("");
    std::any thing = 3;
    thing = std::string("anything");
    std::function<int(int)> twice = [](int x) { return x * 2; };
    std::complex<double> z{1.5, -2};
    std::atomic<int> count = 3;
    count++;
    std::chrono::milliseconds wait{250};
    std::reference_wrapper<std::string> alias = *some;
    std::ostringstream out;
    out << std::get<1>(row) << ' ' << good.value_or(0);
    std::string joined = out.str();
    return twice(*good) + (int)bad.error().size() + (int)joined.size() + (int)wait.count() + (int)z.real() + count + (int)alias.get().size() + named.second.x + (int)shape.index();
}

static std::generator<int> squares(int n)
{
    for (int i = 0; i < n; i++) co_yield i * i;
}
static int unusual()
{
    int sum = 0;
    for (int x : squares(4)) sum += x;
    try {
        std::vector<int>{1}.at(4);
    } catch (const std::out_of_range &e) {
        sum += e.what()[0] != 0;
    }
    std::istringstream in("3 4.5 word");
    int a;
    double b;
    std::string c;
    in >> a >> b >> c;
    std::string text = "short";
    text += " and then it grows beyond the object";
    text.erase(5);
    text.clear();
    std::wstring wide = L"wide";
    std::u8string bytes = u8"é";
    return sum + a + (int)b + (int)c.size() + (int)wide.size() + (int)bytes.size();
}

int main()
{
    int total = sequences();
    total += associative();
    total += adapters();
    total += owners();
    total += small_types();
    total += unusual();
    std::cout << total << "\n";
}
