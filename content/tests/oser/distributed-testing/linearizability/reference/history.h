/* What clients saw of one key, and whether that can be explained. */
#pragma once
#include <optional>
#include <string>
#include <vector>

struct Operation {
    int id;
    enum Kind { Put, Get } kind;
    std::string value;
    long long called;
    std::optional<long long> returned;
};

enum class Verdict { Linearizable, Violation, Inconclusive };

struct Decision {
    Verdict verdict;
    std::vector<int> order;
};

/* Looks for an order of the operations that fits their times and their answers. */
Decision linearize(const std::string &initial, const std::vector<Operation> &history);
