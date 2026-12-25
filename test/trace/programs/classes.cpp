// C++ as people write it in exercises: classes of every shape, references to what lives and dies, lambdas, templates,
// exceptions, coroutines, and what the library gives back.
#include <algorithm>
#include <array>
#include <bitset>
#include <chrono>
#include <complex>
#include <coroutine>
#include <deque>
#include <expected>
#include <functional>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <numeric>
#include <optional>
#include <ranges>
#include <set>
#include <span>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <variant>
#include <vector>

struct Base { int id = 1; virtual ~Base() = default; virtual int area() const { return 0; } };
struct Left : virtual Base { int l = 2; int area() const override { return l; } };
struct Right : virtual Base { int r = 3; };
struct Both : Left, Right { int b = 4; int area() const override { return id + l + r + b; } };
struct Empty {};
struct Small : Empty { [[no_unique_address]] Empty e; char c = 's'; };
class Account {
    static inline int made = 0;
    static constexpr double rate = 0.05;
    double balance;
    mutable int asked = 0;
    const int number;
    int &counter;
public:
    Account(double b, int &c) : balance(b), number(++made), counter(c) { counter++; }
    Account(const Account &o) : balance(o.balance), number(++made), counter(o.counter) { counter += 10; }
    double get() const { asked++; return balance * (1 + rate); }
    Account &operator+=(double x) { balance += x; return *this; }
    friend Account operator+(Account a, double x) { a += x; return a; }
    static int count() { int now = made; return now; }
};
template <class T, int N> struct Ring {
    T items[N]{};
    int at = 0;
    template <class... A> void push(A... a) { ((items[at++ % N] = a), ...); }
    T sum() const { T s{}; for (const T &x : items) s += x; return s; }
};
enum class Level : unsigned char { low = 1, high = 200 };
enum Plain { ten = 10, twenty = 20 };
union Raw { int i; float f; };

template <class T> struct Generator {
    struct promise_type {
        T value{};
        Generator get_return_object() { return Generator{std::coroutine_handle<promise_type>::from_promise(*this)}; }
        std::suspend_always initial_suspend() { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        std::suspend_always yield_value(T v) { value = v; return {}; }
        void return_void() {}
        void unhandled_exception() { throw; }
    };
    std::coroutine_handle<promise_type> h;
    explicit Generator(std::coroutine_handle<promise_type> h) : h(h) {}
    Generator(Generator &&o) : h(std::exchange(o.h, {})) {}
    ~Generator() { if (h) h.destroy(); }
    bool next() { h.resume(); return !h.done(); }
};
static Generator<int> squares(int n)
{
    int last = 0;
    for (int i = 0; i < n; i++) {
        last = i * i;
        co_yield last;
    }
    last = -1;
}

static int classes()
{
    int counter = 0;
    Both both;
    Base *base = &both;
    Right &right = both;
    right.r = 30;
    Small small;
    Account a(100, counter), b = a + 5;
    a += 1;
    Ring<double, 3> ring;
    ring.push(1.5, 2.5, 3);
    Ring<int, 2> two{{7, 8}};
    int area = base->area();
    return area + right.id + (int)a.get() + (int)b.get() + counter + (int)ring.sum() + two.sum() + small.c + Account::count();
}

static std::string longest(const std::vector<std::string> &all)
{
    std::string best;
    for (const auto &s : all)
        if (s.size() > best.size())
            best = s;
    return best;
}
static int references()
{
    const std::string &temporary = std::string("kept ") + "alive";
    int &&moved = 40 + 2;
    moved++;
    int n = 5;
    const int &c = n;
    const long &widened = n;
    n++;
    auto &&any = longest({"a", "abc", "ab"});
    std::vector<std::string> words{"one", "three"};
    auto &last = words.back();
    last += "!";
    std::string_view view = std::string_view(words[1]).substr(1, 3);
    int (&array)[3] = *new int[1][3]{{1, 2, 3}};
    const auto [x, y] = std::pair{1, 2.5};
    auto &[k, v] = *std::map<int, char>{{1, 'c'}}.begin();
    (void)k, (void)v;
    Level level = Level::high;
    Plain plain = twenty;
    std::string moved_from = "a string that does not fit in the object itself";
    std::string into = std::move(moved_from);
    int r = (int)temporary.size() + moved + c + (int)widened + (int)any.size() + (int)view.size() + array[2] + x + (int)y + (int)level + plain + (int)into.size();
    delete[] &array;
    return r;
}

static int lambdas()
{
    int n = 3;
    std::string name = "captured";
    auto by_value = [n, name](int k) { int here = n * k; return here + (int)name.size(); };
    auto by_reference = [&](int k) { n += k; name += '.'; return n; };
    auto counting = [count = 0]() mutable { return ++count; };
    auto generic = [](auto a, auto b) { auto s = a + b; return s; };
    int r = by_value(2) + by_reference(4) + counting() + counting() + generic(1, 2.5);
    std::function<int(int)> fact = [&fact](int k) { return k < 2 ? 1 : k * fact(k - 1); };
    r += fact(4);
    int (*plain)(int) = [](int q) { return q + 1; };
    int (Base::*method)() const = &Base::area;
    int Left::*member = &Left::l;
    Left left;
    r += plain(1) + (left.*method)() + left.*member;
    std::vector<int> v{5, 3, 9};
    std::sort(v.begin(), v.end(), [](int a, int b) { return a > b; });
    r += std::accumulate(v.begin(), v.end(), 0, [n](int a, int b) { return a + b * n; });
    struct Local { int z; int twice() const { return z * 2; } } local{4};
    return r + local.twice();
}

struct Noisy { int n; Noisy(int n) : n(n) {} ~Noisy() { n = -1; } };
struct Refused : std::runtime_error { int code; Refused(int c) : std::runtime_error("refused"), code(c) {} };
static int thrower(int depth)
{
    Noisy guard(depth);
    if (!depth)
        throw Refused(7);
    int r = thrower(depth - 1);
    return r + guard.n;
}
static int exceptions()
{
    int caught = 0;
    try {
        caught = thrower(2);
    } catch (const Refused &e) {
        int code = e.code;
        caught += code;
        try {
            Noisy inner(5);
            throw 3;
        } catch (int x) {
            caught += x;
        } catch (...) {
            caught = 0;
        }
    }
    int i = 0;
    while (i < 3) {
        try {
            if (i == 1)
                throw std::string("one");
        } catch (std::string &s) {
            s += "!";
            caught += (int)s.size();
        }
        i++;
    }
    return caught;
}

static int library()
{
    int zeros[5];
    std::fill(std::begin(zeros), std::end(zeros), 0);
    std::array<int, 4> run;
    std::iota(run.begin(), run.end(), 0);
    int a = 0, b = 0;
    std::swap(a, b);
    std::bitset<10> bits(5);
    std::complex<double> z(1, -2);
    std::span<int> part(run.data() + 1, 2);
    std::optional<std::string> maybe;
    maybe = "now";
    std::expected<int, std::string> fine = 3, bad = std::unexpected("why");
    std::variant<int, double, std::string> v = 2.5;
    v = "text";
    std::tuple<int, std::string, char> t{1, "two", '3'};
    auto unique = std::make_unique<Both>();
    std::shared_ptr<Base> shared = std::make_shared<Left>(), other = shared;
    std::weak_ptr<Base> weak = shared;
    std::unordered_map<std::string, int> counts;
    for (auto w : {"a", "b", "a"})
        counts[w]++;
    std::map<std::string, std::vector<int>> groups;
    groups["x"].push_back(1);
    groups["x"].push_back(2);
    std::list<int> list{1, 2, 3};
    list.remove(2);
    std::deque<char> deque(3, 'd');
    std::set<int, std::greater<>> down{1, 3, 2};
    std::vector<bool> flags{true, false, true};
    std::vector<std::pair<int, std::string>> pairs{{1, "a"}, {2, "b"}};
    std::istringstream in("4 word 0");
    int four, zero;
    std::string word;
    in >> four >> word >> zero;
    std::chrono::milliseconds wait{1500};
    auto evens = run | std::views::filter([](int x) { return x % 2 == 0; });
    int even = 0;
    for (int x : evens)
        even += x;
    Raw raw{.f = 1.0f};
    std::function<int()> f = [&] { return a + 1; };
    auto it = counts.find("a");
    auto where = std::ranges::find(run, 2);
    return zeros[2] + run[3] + a + b + (int)bits.count() + (int)z.imag() + part[1] + (int)maybe->size() + *fine + (int)bad.error().size() + (int)v.index() + std::get<0>(t) + unique->area() + other->area() + (int)weak.use_count() + (int)groups["x"].size() + (int)list.size() + (int)deque.size() + *down.begin() + flags[2] + pairs[1].first + four + zero + (int)word.size() + (int)wait.count() + even + raw.i + f() + it->second + *where;
}

static int generators()
{
    int sum = 0;
    auto g = squares(4);
    while (g.next()) {
        int got = g.h.promise().value;
        sum += got;
    }
    return sum;
}

int main()
{
    int r = classes();
    r += references();
    r += lambdas();
    r += exceptions();
    r += library();
    r += generators();
    std::cout << r << "\n";
}
