#include <iostream>
#include <string>
#include <string_view>
#include <vector>

/* The members are values, so the copies the compiler writes are independent and nothing has to be released by hand. */
class text_buffer {
public:
    text_buffer() = default;
    text_buffer(const text_buffer &other) : current(other.current) {}
    text_buffer &operator=(const text_buffer &) = default;

    void append(std::string_view added)
    {
        // The length first: `added` may be a view of this very text, which moves when it grows.
        std::string longer = current;
        longer += added;
        lengths.push_back(current.size());
        current = std::move(longer);
    }

    bool undo()
    {
        if (lengths.empty())
            return false;
        current.resize(lengths.back());
        lengths.pop_back();
        return true;
    }

    const std::string &text() const
    {
        return current;
    }

private:
    std::string current;
    std::vector<std::size_t> lengths; // of the text before each edit
};

int main()
{
    text_buffer b;
    b.append("red");
    std::cout << b.text() << '\n';
    b.append(" fox");
    std::cout << b.text() << '\n';
    b.undo();
    std::cout << b.text() << '\n';
}
