---
name: production-multimodal-table-to-dict
title: A row that can stand alone (tables in a search)
tags: [retrieval, documents, multimodal]
difficulty: Beginner
---

## Statement

"North, 80, 75". Taken out of its table, a row says nothing: the meaning is in the header and in the title, and these stand somewhere else. A search over documents finds single pieces of text. So before a table goes into it, every row takes along what is needed to understand it.

Write two functions:

- `rows_to_records(header, rows)` returns a list of dictionaries, one for each row, from the name of the column to the cell. `header` is a list of texts, and `rows` is a list of lists of texts. If a row is shorter than the header, the columns without a cell are not in its dictionary. If it is longer, the cells beyond the header are dropped.
- `record_to_text(title, record)` returns one line for a search, such as `"Staff. region: North, 2023: 80, 2024: 75"`: the title and a period, then the names and the cells in the order of the dictionary. Empty cells, `""`, are left out.

### Example

Two tables have the same header. The question is about the staff in the north in 2024. Each row gets a point for each word of the question that is found in it.

```python
import re
header = ["region", "2023", "2024"]
tables = {"Revenue": [["North", "12", "15"], ["South", "20", "18"]],
          "Staff": [["North", "80", "75"], ["South", "61", "64"]]}
question = {"staff", "north", "2024"}
for title, rows in tables.items():
    for row, record in zip(rows, rows_to_records(header, rows)):
        for text in (" | ".join(row), record_to_text(title, record)):
            points = len(question & set(re.findall(r"\w+", text.lower())))
            print(points, "points:", text)
```

```text output
1 points: North | 12 | 15
2 points: Revenue. region: North, 2023: 12, 2024: 15
0 points: South | 20 | 18
1 points: Revenue. region: South, 2023: 20, 2024: 18
1 points: North | 80 | 75
3 points: Staff. region: North, 2023: 80, 2024: 75
0 points: South | 61 | 64
2 points: Staff. region: South, 2023: 61, 2024: 64
```

### Rules

- The names in the header are all different.
- Every record has at least one cell that is not empty.
- Cells are texts and stay as they are, also if they look like numbers.
- `header` and `rows` are not changed.

### Hints

<details>
<summary>Hint 1: two lists side by side</summary>

`zip(header, row)` gives pairs and stops at the end of the shorter list. That is what the rule about short and long rows asks for.

</details>

<details>
<summary>Hint 2: a list with commas in between</summary>

`", ".join(parts)` puts a comma between the parts and none at the end.

</details>

## Explanation

The bare rows get one point each for "North", and nothing tells revenue from staff. The full line of the right row gets all three points. For a search with embeddings, the same is true: the vector of "North | 80 | 75" is near other lists of numbers, and the vector of the full line is near a question about staff.

The title, and often the unit, is part of what a row needs. "80" can be people, percent or millions. If the unit stands in the caption, take the caption as the title.

A missing cell is not mentioned. If it said "2024: ", a model that reads the line could take the gap for an answer, or for a zero. Real tables have more traps. Merged cells arrive as one full cell and several empty ones, although all rows mean the same region. Then the value has to be copied down first. And a header can span two lines.

One kind of question remains out of reach: "Which region has grown the most?" No single row holds the answer. For such questions, one keeps the whole table in addition, or lets a model write a query and a program compute the answer. That is one more reason to have records, since they go into a database as they are.

## Afterwards

<details>
<summary>What is missing in a bare row, so that a search does not find it?</summary>

The names of the columns and the title of the table. The cells alone do not say what they are about.

</details>

<details>
<summary>What would happen if two columns had the same name?</summary>

A dictionary holds each name once, so the later cell would replace the earlier one without a warning. One has to make the names different first.

</details>

<details>
<summary>Which questions about a table can a search over rows not answer?</summary>

Those that need many rows at once, such as sums, means and the largest value.

</details>
