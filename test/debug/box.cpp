#include <iostream>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

struct Shape {
    std::string name;
    virtual ~Shape() = default;
    virtual double area() const = 0;
};
struct Square : Shape {
    double side;
    explicit Square(double s) : side(s) { name = "square"; }
    double area() const override { return side * side; }
};

int risky(int n)
{
    if (n > 2) throw std::out_of_range("n is too large");
    return n;
}

int main()
{
    std::vector<int> v { 3, 1, 2 };
    std::string word = "hello, world";
    std::map<std::string, int> ages { { "ada", 36 }, { "alan", 41 } };
    std::unordered_map<int, std::string> names { { 1, "one" } };
    std::set<int> seen { 5, 6 };
    std::optional<int> maybe = 4;
    std::optional<int> none;
    std::unique_ptr<Shape> shape = std::make_unique<Square>(2.5);
    std::shared_ptr<int> shared = std::make_shared<int>(9);
    std::vector<std::vector<int>> grid { { 1, 2 }, { 3, 4 } };
    std::vector<int> big(100000, 7);
    v.push_back(4);
    int &first = v[0];
    first = 30;
    try {
        risky(5);
    } catch (const std::exception &e) {
        std::cout << e.what() << "\n";
    }
    std::cout << shape->area() << " " << word << "\n";
    return 0;
}
