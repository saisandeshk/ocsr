---
name: net-longest-prefix
title: Many signs point the way, and the most exact one counts (longest prefix match)
tags: [networking, tries, bits]
difficulty: Intermediate
---

## Statement

In 2008, YouTube could not be reached from most of the world for about two hours. A provider in Pakistan had wanted to block it for its own customers, and by mistake told the whole Internet: these 256 addresses are with me. YouTube itself had announced a block of 1,024 addresses that contained them. Nobody checks such claims by default, and all routers did what they always do. If several entries of their table fit, the *most exact* one wins.

An IPv4 address is a number with 32 bits, written as four numbers from 0 to 255, such as `10.1.7.9`. A *prefix* such as `10.1.0.0/16` means all addresses that agree with `10.1.0.0` in the first 16 bits. The table of a router has a next station for each prefix.

Write a class `Routes`. It is empty at first.

- `add(prefix, hop)` stores the next station `hop` for a prefix. If there is an entry for it already, it is replaced.
- `remove(prefix)` takes the entry out. It is a `KeyError` if there is none.
- `find(address)` returns the station of the longest prefix that contains the address, or `None` if no prefix does.

`bits(address)` is given. It turns an address in the usual form into its number.

### Example

```python
routes = Routes()
routes.add("0.0.0.0/0", "provider")
routes.add("10.0.0.0/8", "office")
routes.add("10.1.0.0/16", "lab")
routes.add("10.1.7.0/24", "test machines")

for address in ("10.1.7.9", "10.1.8.9", "10.2.0.1", "10.10.7.9", "8.8.8.8"):
    print(f"{address:10} {routes.find(address)}")
routes.remove("10.1.0.0/16")
print(routes.find("10.1.7.9"), "|", routes.find("10.1.8.9"))
```

```text output
10.1.7.9   test machines
10.1.8.9   lab
10.2.0.1   office
10.10.7.9  office
8.8.8.8    provider
test machines | office
```

The prefix of length 0 fits every address, so it is the way for everything that nobody knows.

### Rules

- Bits of the prefix behind its length do not matter: `10.1.2.3/16` is the same prefix as `10.1.0.0/16`.
- The lengths go from 0 to 32. The order in which entries were added does not matter.
- A router has to do this for every packet. The last test has 100,000 prefixes and asks 50,000 times, so `find` must not go through the table.

### Hints

<details>
<summary>Hint 1: there are only 33 lengths</summary>

For one fixed length, the question "is there an entry for this address?" is a look into a dictionary. What is the key, if only the first 16 bits count?

</details>

<details>
<summary>Hint 2: the other way, a tree of bits</summary>

Put the prefixes into a tree in which each step to the left is a 0 and each step to the right a 1. An address walks down from the root. What does it have to remember on its way?

</details>

## Explanation

Both ways work. The dictionaries, one for each length, are asked from the longest to the shortest, at most 33 times. The tree takes one step for each bit, at most 32, and remembers the last station that it has passed. The full table of the Internet has about a million prefixes, and neither of the two gets slower with it.

Real routers have a few nanoseconds for a packet. Large ones use a special memory that compares an address with all entries *at the same time* (TCAM), which is quick and gets hot. Linux uses a tree in which several bits are taken in one step, and paths without a fork are left out.

Why is the most exact entry the right one? It makes exceptions possible. One says "all of 10 is in the office" and then "but this small part is in the lab", without cutting the large block into pieces. Tables stay small, and a change in one place does not concern the rest.

This is also what made the accident possible. A block of 256 addresses is more exact than one of 1,024, so the wrong claim won everywhere, however far away. YouTube defended itself with the same rule and announced two blocks of 128 addresses each. Today, many networks sign what they are allowed to announce (RPKI), and others throw away what is not covered by a signature.

The same rule is found in other places: a web server takes the longest path that fits, and a firewall with the *first* rule that fits is a different thing, where the order matters.

## Afterwards

<details>
<summary>What does a router do if several entries fit an address?</summary>

It takes the one with the longest prefix, because this one describes the smallest group of addresses.

</details>

<details>
<summary>What does the entry 0.0.0.0/0 mean?</summary>

It fits every address, as the shortest possible prefix. So it is used only if nothing else fits, and it leads to the provider.

</details>

<details>
<summary>How can one network take over the traffic of another by mistake?</summary>

By announcing a smaller part of its addresses. The more exact prefix wins in every router that hears of it.

</details>
