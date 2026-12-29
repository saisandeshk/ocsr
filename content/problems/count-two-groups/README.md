---
name: count-two-groups
title: It has to be there, so go and find it (the pigeonhole principle)
tags: [combinatorics, proofs, search]
difficulty: Intermediate
---

## Statement

Write down any ten numbers below 100. Among them there are always two groups with the same sum, whatever you choose. One can prove that without looking at the numbers, and the reason is this: if more things are put into boxes than there are boxes, then one box contains two of them. The principle says that something exists. A program has to find it.

Write three functions.

- `same_hands(people, handshakes)` gets the number of people at a party, with the names $0, \dots, \text{people} - 1$, and a list of pairs who shook hands. It returns two different people who shook the same number of hands.
- `block(numbers)` gets $n$ whole numbers and returns a pair $(i, j)$ with $i < j$, so that the sum of `numbers[i:j]` is divisible by $n$.
- `two_groups(numbers)` returns two lists of numbers from the list with the same sum. No place of the list is used twice, and neither of the two is empty.

### Example

Five people, seven numbers, and ten numbers below 100.

```python
print(sorted(same_hands(5, [(0, 1), (0, 2), (0, 3), (1, 2), (3, 4)])))
i, j = block([3, 1, 4, 1, 5, 9, 2])
print(0 <= i < j <= 7, sum([3, 1, 4, 1, 5, 9, 2][i:j]) % 7)
numbers = [7, 98, 45, 62, 81, 29, 90, 53, 14, 71]
left, right = two_groups(numbers)
print(sum(left) == sum(right), set(left) & set(right))
print(set(left + right) <= set(numbers))
```

```text output
[1, 2]
True 0
True set()
True
```

### Rules

- There are at least two people. Every pair appears at most once in the list, and nobody shakes their own hand.
- `block` gets at least one number, and they can be negative or 0. 100 000 numbers take less than a second.
- In `two_groups`, the $n$ numbers are positive, and their sum is less than $2^n - 1$. This makes sure that there is a solution. A number that is twice in the list can be used twice.
- `two_groups` gets at most 30 numbers and takes less than a second. $2^{30}$ choices are too many to look at all of them.
- If there are several answers, any of them is accepted.

### Hints

<details>
<summary>Hint 1: blocks and running sums</summary>

The sum of a block is a difference of two running sums. When is such a difference divisible by $n$?

</details>

<details>
<summary>Hint 2: groups that overlap</summary>

First look for two different choices with the same sum, even if they have numbers in common. What happens if you take out of both what they have in common?

</details>

<details>
<summary>Hint 3: stop early</summary>

Take the numbers one after the other. Keep a dictionary from each sum that you can reach to a choice that reaches it. As soon as a sum appears for the second time, you are done.

</details>

## Theory

### Three times the same argument

*Hands.* With $n$ people, each one shook between 0 and $n - 1$ hands. That is $n$ possible numbers for $n$ people, and so it looks as if all could be different. But 0 and $n - 1$ cannot both occur: somebody who shook all hands also shook the hand of the one who shook none. So at most $n - 1$ numbers are left for $n$ people, and two people share one.

*Blocks.* The running sums $S_0 = 0, S_1, \dots, S_n$ are $n + 1$ numbers, but there are only $n$ remainders modulo $n$. So two of them, $S_i$ and $S_j$, have the same remainder, and $S_j - S_i$, the sum of the block between them, is divisible by $n$.

*Two groups.* A list with $n$ numbers has $2^n - 1$ choices that are not empty. All their sums lie between 1 and the sum $M$ of the whole list. If $M < 2^n - 1$, there are more choices than sums, so two different choices have the same sum. Take away from both what they have in common. The sums stay equal, and the groups are now apart. Neither is empty: if one of them was, the other would have the sum 0, and since the numbers are positive, it would be empty as well. Then the two choices would have been the same.

For ten numbers below 100 it is $2^{10} - 1 = 1023$, and the sum is at most 945.

### From "there is" to "here it is"

The principle gives a time for the search as well. For blocks, one goes through the running sums with a list of the remainders seen so far, and after at most $n$ steps one remainder is there twice. For the two groups, at most $M + 1$ sums have to be stored before one repeats, and as a rule the repetition comes much earlier. If the sums are spread like random numbers, about $\sqrt{M}$ of them are enough. It is the same effect by which 23 people are enough for an even chance that two share a birthday.

## Explanation

The same argument shows what no program can do. There are $2^{1000}$ files with 1000 bits, but only $2^{1000} - 1$ files that are shorter. So a program that packs files, and can unpack them again, cannot make each file shorter. If it shortens some, it makes others longer.

Two groups with the same sum have to exist here, and still nobody knows a fast way to find them for long lists. With 90 numbers below $10^{25}$ there are more choices than sums, and yet the search would need far too much time and memory. To know that something exists is not the same as to have it.

The principle is often named after Peter Dirichlet, who used it in the 1830s and spoke of drawers.

## Afterwards

<details>
<summary>What does the pigeonhole principle say?</summary>

If more than n things are put into n boxes, at least one box contains two or more of them.

</details>

<details>
<summary>Why does every list of n whole numbers contain a block with a sum divisible by n?</summary>

There are n + 1 running sums, counting the empty one, but only n remainders. Two of them have the same remainder, and the block between them is what you look for.

</details>

<details>
<summary>Why can no program shorten every file?</summary>

There are fewer shorter files than files of the given length. Two files would get the same short form, and then one could not unpack it.

</details>
