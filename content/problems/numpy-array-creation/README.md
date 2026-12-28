---
name: numpy-array-creation
title: One gap, and it is another customer (which type does an array get?)
tags: [numpy, dtypes, missing-values]
difficulty: Intermediate
---

## Statement

Customer 9007199254740993 has bought something. In the next row, the number of the customer is missing. `np.array` has to find one type that fits all values, and since `nan` exists only among the floats, the whole column becomes `float64`. Now the customer is called 9007199254740992, and that is somebody else. A float has 53 bits for its digits, and this number needs 54.

So keep the numbers and the gaps apart: an array with whole numbers, and a mask that says which of them are known. This is how the type `Int64` of pandas is made inside.

Write three functions.

- `with_gaps(values)` takes a list of whole numbers and `None`. It returns a pair `(numbers, known)`, both $(N,)$: an `int64` array with a 0 at each gap, and a `bool` array.
- `add(a, b)` adds two such pairs and returns a pair. A sum is known only if both parts are.
- `survives(ids)` takes an `int64` array $(N,)$ and returns a mask: which of the numbers are still the same after a trip through `float64`?

### Example

```python
for values in ([7, 8], [7, np.nan], [7, None], [7, "8"]):
    print(np.array(values).dtype, end="  ")
print(int(np.array([9007199254740993, np.nan])[0]))
print(with_gaps([7, None, 9]))
print(add(with_gaps([1, 2, None]), with_gaps([10, None, None])))
print(survives(np.array([2**53 - 1, 2**53, 2**53 + 1, 2**53 + 2])))
```

```text output
int64  float64  object  <U21  9007199254740992
(array([7, 0, 9]), array([ True, False,  True]))
(array([11,  0,  0]), array([ True, False, False]))
[ True  True False  True]
```

### Rules

- `numbers` is always `int64`, also if there are only gaps or no values at all. The numbers lie between $-2^{62}$ and $2^{62}$.
- Behind a gap there is always a 0 in `numbers`, in the result of `add` as well.
- Whether a number survives has to be computed for each number, not guessed from its size: many large numbers do.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: no float on the way</summary>

If you make an array first and look for the gaps afterwards, the damage may be done. Look for the gaps in the list, and put a 0 in their place before NumPy sees the values.

</details>

<details>
<summary>Hint 2: there and back</summary>

`x.astype(np.float64)` goes there, and `.astype(np.int64)` comes back. What do you compare, and in which type?

</details>

## Theory

### One type for all

An array is a row of equal boxes, so all values need the same type. `np.array` takes the smallest one that has room for every value in the list:

| in the list | type | what happens |
| --- | --- | --- |
| whole numbers | `int64` | |
| one of them with a point, or `nan` | `float64` | large whole numbers lose digits |
| a text | `<U21` or similar | all numbers become texts |
| `None` | `object` | boxes with pointers, slow, and `sum` fails |

### Which numbers a float can hold

A `float64` stores 53 binary digits and a power of two. So up to $2^{53}$ every whole number has a place of its own. From there to $2^{54}$ only every second one has, then every fourth, and so on. $2^{53} + 2$ survives and $2^{53} + 1$ does not. $2^{60}$ is exact, since it has a single digit 1.

## Explanation

Numbers that name something, such as customers, orders or posts, often have 17 to 19 digits, because machines hand them out without talking to each other. They are larger than $2^{53} \approx 9 \cdot 10^{15}$. In a join, a row without a partner gets a gap, and with it the whole column becomes `float64`. Nothing looks wrong, except that some rows no longer find each other.

With the mask, a gap costs one more byte per value, and nothing else changes. In pandas you get it with `dtype="Int64"`, with a capital letter, or with the types of Arrow. For keys with which nobody calculates, a text is a good choice too. The same trouble exists between programs: JavaScript has only floats, so services send such numbers as texts.

Comparing in the wrong type hides the loss. `ids == ids.astype(float)` turns both sides into floats first, and then says that all is well.

## Afterwards

<details>
<summary>Why does a column of whole numbers become <code>float64</code> when one value is missing?</summary>

`nan` exists only as a float, and all values of an array have the same type.

</details>

<details>
<summary>Up to which size does <code>float64</code> hold every whole number exactly?</summary>

Up to $2^{53}$, about 9 quadrillion. Above that, there are gaps between the numbers.

</details>

<details>
<summary>How does pandas store whole numbers with gaps?</summary>

With the type `Int64`, as two arrays: the numbers, and a mask that says where a value is missing.

</details>
