// Every kind of value C++ adds, and the library types people use every day.
#include <array>
#include <atomic>
#include <deque>
#include <forward_list>
#include <functional>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <optional>
#include <queue>
#include <set>
#include <sstream>
#include <stack>
#include <string>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <variant>
#include <vector>
#define SEE(x) std::cout << "@" #x "=" << (x) << "\n"
#define SAY(name, text) std::cout << "@" name "=" << text << "\n"

struct Animal { int legs = 4; std::string name; virtual ~Animal() = default; virtual int noise() const { return 0; } };
struct Named { long id = 77; };
struct Dog : Animal, Named { double weight = 12.5; int noise() const override { return legs * 2; } };
template <class T> struct Stack { T items[4]; int top = 0; void push(T x) { items[top++] = x; } T pop() { return items[--top]; } };
enum class Level : short { low = 1, high = 300 };
namespace shop { struct Item { std::string name; int price; }; int total = 5; }
struct Tree { int key; std::unique_ptr<Tree> left, right; };

static int by_reference(int &x, const std::string &s, std::vector<int> copy) { x += (int)s.size() + (int)copy.size(); SEE(x); SAY("s", '"' << s << '"'); SAY("copy", "[7, 8, 9]"); return x; }
static long triple(long n) { auto f = [&n](long k) { long inner = n * k; SEE(inner); return inner; }; return f(3); }

int main() {
    Dog dog; dog.name = "Rex"; Animal &animal = dog; int n = 3; int &alias = n; alias++; Level level = Level::high; Stack<int> stack; stack.push(5); stack.push(6); Stack<double> reals; reals.push(0.5);
    SEE(dog.legs); SEE(dog.id); SEE(dog.weight); SAY("dog.name", "\"Rex\""); SEE(n); SAY("level", "high"); SEE(stack.items[1]); SEE(stack.top); SEE(reals.items[0]); SEE(animal.noise()); SEE(shop::total); SEE(triple(n));
    std::string small = "short", large(100, 'x'), none; std::string_view view = small; std::vector<int> v{1, 2, 3}, empty; v.push_back(4); std::vector<std::string> words{"a", "bc"}; std::vector<std::vector<int>> nested{{1}, {2, 3}}; std::array<int, 3> fixed{9, 8, 7}; std::vector<shop::Item> items{{"pen", 2}, {"ink", 7}};
    SAY("small", "\"short\""); SEE(large.size()); SAY("none", "\"\""); SAY("view", "\"short\""); SAY("v", "[1, 2, 3, 4]"); SEE(v[3]); SAY("empty", "[]"); SAY("words", "[\"a\", \"bc\"]"); SAY("nested", "[[1], [2, 3]]"); SEE(nested[1][1]); SAY("fixed", "[9, 8, 7]"); SEE(items[1].price); SAY("items[0].name", "\"pen\"");
    std::map<std::string, int> ages{{"zoe", 3}, {"amy", 4}, {"max", 5}}; std::set<int> set{5, 1, 3}; std::multimap<int, char> multi{{1, 'a'}, {1, 'b'}}; std::unordered_map<int, std::string> one{{7, "seven"}}; std::unordered_set<std::string> only{"x"}; std::list<int> list{3, 2, 1}; std::forward_list<int> forward{4, 5}; std::deque<int> deque; for (int i = 0; i < 300; i++) deque.push_back(i); for (int i = 0; i < 299; i++) deque.pop_front(); deque.push_front(-1);
    SAY("ages", "{\"amy\": 4, \"max\": 5, \"zoe\": 3}"); SAY("set", "{1, 3, 5}"); SAY("multi", "{1: 'a', 1: 'b'}"); SAY("one", "{7: \"seven\"}"); SAY("only", "{\"x\"}"); SAY("list", "[3, 2, 1]"); SAY("forward", "[4, 5]"); SAY("deque", "[-1, 299]");
    std::unique_ptr<int> unique = std::make_unique<int>(42), nobody; std::shared_ptr<Dog> shared = std::make_shared<Dog>(), again = shared; std::weak_ptr<Dog> weak = shared; std::optional<int> maybe = 6, nothing; std::pair<int, std::string> pair{1, "one"}; std::tuple<int, double, char> tuple{1, 2.5, 'z'}; std::variant<int, std::string> either = "text"; std::atomic<int> atom{8}; std::queue<int> queue; queue.push(1); queue.push(2); std::priority_queue<int> heap; for (int x : {3, 9, 4}) heap.push(x);
    SEE(*unique); SAY("nobody", "empty"); SEE(shared->weight); SAY("maybe", "6"); SAY("nothing", "empty"); SAY("pair", "{first: 1, second: \"one\"}"); SAY("tuple", "(1, 2.5, 'z')"); SAY("either", "\"text\""); SEE(atom); SAY("queue", "[1, 2]"); SEE(heap.top()); SAY("heap", "[9, 3, 4]");
    auto tree = std::make_unique<Tree>(5); tree->left = std::make_unique<Tree>(3); tree->right = std::make_unique<Tree>(8); SEE(tree->left->key); SEE(tree->right->key);
    int m = 1; SEE(by_reference(m, small, {7, 8, 9})); ages["amy"] = 40; ages.erase("max"); SAY("ages", "{\"amy\": 40, \"zoe\": 3}"); try { throw std::runtime_error("no"); } catch (const std::exception &e) { m = 100; } SEE(m); (void)weak; (void)forward; return 0;
}
