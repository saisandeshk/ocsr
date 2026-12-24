#include <iostream>
#include <string>
#include <string_view>
#include <vector>

/* The fields between the commas, as views into the record. */
std::vector<std::string_view> split(std::string_view record)
{
    (void)record;
    return {};
}

int main()
{
    // Read one line and print its fields in brackets.
}
