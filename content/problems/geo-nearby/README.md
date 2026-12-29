---
name: geo-nearby
title: Next to each other, and not one letter in common (geohash)
tags: [databases, indexing, geometry, system-design]
difficulty: Intermediate
---

## Statement

"What is within 500 meters of here?" An index on the latitude finds a strip around the whole Earth, and one on the longitude another one. A *geohash* turns a place into a short text such as `u09tu`. The more letters two texts have in common at the beginning, the closer the places are. So an ordinary index on texts is enough, and one asks for a prefix.

This is how the text comes about. Cut the world in half, west and east. If the place is in the east (or exactly on the line), write a 1, otherwise a 0. Then cut this half into south and north, and write a 1 for north. Then again west and east within this quarter, and so on, always in turns. Five bits make one letter from the given alphabet `LETTERS`. The text is the name of a rectangle, a *cell*.

And here is the trap: two places that are ten meters apart can lie on different sides of the very first cut. Then their texts have nothing in common. Therefore, one always has to look into the eight neighboring cells as well.

Write three functions.

- `geohash(lat, lon, length)` returns the text with this number of letters.
- `around(code)` returns the set of the codes of the cell and its neighbors, nine at most. In the west and the east, the world goes on on the other side. In the north and the south, it ends.
- `nearby(index, lat, lon, km)` returns the sorted list of all pairs `(distance, name)` with a distance of at most `km`. `index` is a dictionary from a code to a list of triples `(name, lat, lon)`. All codes in it have the same length. Look only into the nine cells around the place.

`distance(lat1, lon1, lat2, lon2)` is given and returns kilometers.

### Example

Two places in Greenwich lie on the two sides of the line with the longitude 0.

```python
places = [("gate", 51.4780, -0.0015), ("tree", 51.4778, 0.0005),
          ("ship", 51.4828, -0.0096), ("tower", 51.5081, -0.0759)]
index = {}
for name, lat, lon in places:
    code = geohash(lat, lon, 6)
    print(name, code)
    index.setdefault(code, []).append((name, lat, lon))
print([(round(km, 2), name) for km, name in nearby(index, 51.4779, 0.0, 0.6)])
print(*sorted(around("gcpuzg")))
```

```text output
gate gcpuzg
tree u10hb5
ship gcpuzu
tower gcpvn2
[(0.04, 'tree'), (0.1, 'gate')]
gcpuzd gcpuze gcpuzf gcpuzg gcpuzs gcpuzu u10hb4 u10hb5 u10hbh
```

Between the gate and the tree there are 140 meters, and already the first letter is different.

### Rules

- `-90 <= lat <= 90` and `-180 <= lon <= 180`. The place `lat = 90` belongs to the northernmost cell and `lon = 180` to the easternmost one.
- The first cut is the one between west and east. The first bit is the highest one of its letter.
- `nearby` relies on `km` being no larger than the shorter side of a cell. It need not check it.
- An index does not contain empty lists for cells without places.

### Hints

<details>
<summary>Hint 1: numbers of columns and rows</summary>

With 6 letters, there are 30 bits, 15 for the longitude and 15 for the latitude. So the world has $2^{15}$ columns and as many rows. In which column is a longitude? The bits of this number are the ones that you need, and they only have to be mixed with those of the row.

</details>

<details>
<summary>Hint 2: the neighbor to the right</summary>

In the text itself, it is hard to see which cell is next. But if you turn it back into a column and a row, it is `column + 1`.

</details>

## Theory

### Why nine cells are enough

Let a place lie anywhere in its cell, and let the distance $r$ be at most the shorter side of a cell. If one goes $r$ to the right, one leaves the cell but not the one next to it, since that would need more than a whole width. The same holds in every direction. So the whole circle lies within the nine cells.

They cover an area of nine cells, and the circle at most $\pi r^2 \le 3.15$ cells. So about two thirds of what one finds there is too far away and has to be thrown out with the exact distance. If the cells are much larger than the circle, it is worse. So one chooses the longest code whose cells are still at least as large as the distance.

## Explanation

The cells do not have the same size everywhere. A cell with 6 letters is 1.2 kilometers wide at the equator and 0.6 kilometers high. In Greenwich, it is only 0.76 kilometers wide, and near the poles, it is hardly anything, since the lines of longitude run together. So a length that is right for Singapore may be too long for Norway. Google's S2 avoids this by projecting the Earth onto the six sides of a cube.

A second weakness is the crowd. In the middle of a large city, there are ten thousand places in a cell, and in the desert none for a hundred cells. A tree that divides a cell only when it is full adapts itself to this. A geohash is still often preferred, since it needs nothing but a column of text and the index that every database has.

If you put two numbers into one in this way, bit by bit in turns, you get the same curve that is used to [sort tables by two columns at once](col-zone-maps). It jumps now and then, and these jumps are the places where neighbors have different texts.

For friends that move, one would have to change the index with each step. There, one stores the last position only, with an expiry date, and sends changes to those who want to know about them.

## Afterwards

<details>
<summary>How is a geohash made from a latitude and a longitude?</summary>

The world is halved in turns, west and east, then south and north. Each step gives one bit, and five bits make a letter.

</details>

<details>
<summary>Two places have quite different geohashes. Are they far apart?</summary>

Not necessarily. They can lie on the two sides of one of the first cuts, a few meters from each other. The other direction holds: a long common beginning means that they are close.

</details>

<details>
<summary>Why does a search look into nine cells?</summary>

The place may lie at the edge of its cell. If the distance is not larger than a cell, everything that is near enough lies in the cell or one of its eight neighbors.

</details>
