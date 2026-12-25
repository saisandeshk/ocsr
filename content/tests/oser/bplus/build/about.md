The tests come in two parts. The first is in C++ and uses this, besides `page`, `record` and `no_page` of the [first step](page.md):

```cpp
/* An index as it lies on the disk: its pages, and the ID of the root,
   which no page tells. */
struct image { std::vector<page> pages; std::uint16_t root; };

/* Builds the index. Nothing if the keys do not increase. */
std::optional<image> build(const std::vector<record> &records);
```

- The leaves are the fewest that hold all records, and so are the pages of each level above for the level below it. In a level all pages are as full as each other, or the first ones have one entry more.
- Each page is written once, and all of them belong to the tree. In which order they lie on the disk is up to you: the tests begin at the root and follow the children and the links.

The second part starts the program, as the exercise says: it reads a number of records, builds the keys 1 to that number, and prints how many pages and levels there are.

You need your pages of the steps before here. Copy their code into this file, or keep it in a file beside this one and include it.
