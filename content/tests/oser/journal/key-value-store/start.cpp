#include <iostream>
#include <string>
#include <vector>

/* Each of these returns the status that the program ends with. */
static int put(const std::string &key, const std::string &value)
{
    std::cerr << "kv: put " << key << ' ' << value << " is not written yet\n";
    return 2;
}

static int get(const std::string &key)
{
    std::cerr << "kv: get " << key << " is not written yet\n";
    return 2;
}

static int remove(const std::string &key)
{
    std::cerr << "kv: delete " << key << " is not written yet\n";
    return 2;
}

static int compact()
{
    std::cerr << "kv: compact is not written yet\n";
    return 2;
}

int main(int argc, char **argv)
{
    const std::vector<std::string> args(argv + 1, argv + argc);
    if (args.size() == 3 && args[0] == "put")
        return put(args[1], args[2]);
    if (args.size() == 2 && args[0] == "get")
        return get(args[1]);
    if (args.size() == 2 && args[0] == "delete")
        return remove(args[1]);
    if (args.size() == 1 && args[0] == "compact")
        return compact();
    std::cerr << "usage: kv put KEY VALUE | get KEY | delete KEY | compact\n";
    return 2;
}
