#include <iostream>
#include <string>
#include <string_view>
#include <vector>

class text_buffer {
public:
    void append(std::string_view text)
    {
        (void)text;
    }

    /* False when there is nothing to undo. */
    bool undo()
    {
        return false;
    }

    std::string text() const
    {
        return "";
    }
};

int main()
{
    // Append "red", then " fox", then undo. Print the text after each of them.
}
