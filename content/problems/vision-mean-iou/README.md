---
name: vision-mean-iou
title: How good is a map of classes? (mean IoU)
tags: [computer-vision, segmentation, evaluation]
difficulty: Intermediate
---

## Statement

A network gives a class to every pixel of a street scene: road, car, person. Its share of correct pixels is 96%, and it has not found a single person. The usual measure, the *mean IoU*, gives every class the same weight, however small it is. For one class, the *intersection over union* compares the pixels that were given this class with those that have it:

$$\text{IoU}_c = \frac{\text{pixels with class } c \text{ in both}}{\text{pixels with class } c \text{ in at least one of the two}}$$

Everything can be read off a table of counts. Write two functions:

- `confusion_matrix(pred, target, n_classes)` returns a table of whole numbers, $(K, K)$ with $K$ = `n_classes`. In row $a$ and column $b$ stands the number of pixels whose true class is $a$ and whose predicted class is $b$. `pred` and `target` have the same shape, any one, and hold class numbers. Where `target` is 255, nobody has labeled the pixel, and it is not counted.
- `mean_iou(conf)` takes such a table and returns the pair of the mean IoU, a `float`, and the IoU of each class, $(K,)$. A class that occurs neither in the target nor in the prediction has no IoU. It gets `nan` and is left out of the mean.

### Example

Two pictures. In the first, a part of the car is missed. In the second, the person is.

```python
target = np.zeros((2, 10, 10), dtype=np.uint8)
target[0, 2:6, 2:8] = 1
target[1, 4:7, 4] = 2
pred = target.copy()
pred[0, 2:6, 7] = 0
pred[1, 4:7, 4] = 0
conf = confusion_matrix(pred, target, 3)
print(conf)
mean, each = mean_iou(conf)
print("correct pixels", conf.trace() / conf.sum())
print("road, car, person:", each.round(3), " mean", round(mean, 3))
single = [mean_iou(confusion_matrix(p, t, 3))[0] for p, t in zip(pred, target)]
print("mean of the two pictures:", np.mean(single).round(3))
```

```text output
[[173   0   0]
 [  4  20   0]
 [  3   0   0]]
correct pixels 0.965
road, car, person: [0.961 0.833 0.   ]  mean 0.598
mean of the two pictures: 0.688
```

### Rules

- `pred` and `target` can be `uint8`, as in a file, and `n_classes` up to 200.
- `pred` holds only numbers from 0 to $K - 1$. `target` holds these and 255.
- A class that is only in the target, or only in the prediction, has the IoU 0.
- A table given to `mean_iou` has at least one pixel. No warnings of NumPy.

### Hints

<details>
<summary>Hint 1: a pair as one number</summary>

The pair $(a, b)$ becomes the number $a K + b$, from 0 to $K^2 - 1$. `np.bincount` counts all pairs at once, and `reshape` makes the table. In `uint8`, $a K$ does not fit, so change the type first.

</details>

<details>
<summary>Hint 2: the union in the table</summary>

Row $c$ has all pixels that are truly $c$, and column $c$ all that were called $c$. Their sum counts the diagonal twice.

</details>

## Theory

### Why the counts are added and not the results

The IoU is a quotient. For a whole data set, one can add up numerators and denominators over all pictures and divide once. Or one can divide for each picture and take the mean. The results differ, as the example shows. The usual definition is the first: one table for the whole data set.

There is a practical reason. In a single picture, many classes are missing or have a few pixels. If the network calls three pixels "bus" in a picture without a bus, the IoU of "bus" there is 0, although almost nothing went wrong. In the common table, these three pixels stand beside the thousands of true ones.

Tables can be added, because each entry is a count. So one goes through the data set picture by picture, adds the tables, and calls `mean_iou` once at the end.

## Explanation

The share of correct pixels weights each class with its area. Road and sky fill most of a street scene, so they decide almost alone. In the mean IoU, a person of three pixels in all counts as much as the road. This is also its weakness: with a rare class, the result depends on very few pixels, and it jumps.

The table says more than the result. Row "person", column "road": the persons were taken for road. That is what one needs to know to make the network better.

Compare numbers only if they are made in the same way. Does the background count as a class? Is an absent class left out, or is it counted as 0 or 1? Is it one table for all, or a mean over pictures? Each choice can move the result by several points.

A mistake that costs nothing in the IoU of areas: two persons that stand close together and get marked as one. The measure knows classes, not things. For separate things, one needs [connected components](vision-connected-components) or a detector, and [average precision](vision-average-precision).

## Afterwards

<details>
<summary>A network never predicts "person", though there are persons. Which IoU does the class get, and is it part of the mean?</summary>

0, and yes. Only a class that is in neither the target nor the prediction is left out.

</details>

<details>
<summary>How do you get the IoU of a class from the table?</summary>

The number on the diagonal divided by the sum of its row plus the sum of its column minus the diagonal.

</details>

<details>
<summary>Can the IoU of a class be larger than the share of its pixels that were found?</summary>

No. Both have the same numerator, and the denominator of the IoU has the wrongly marked pixels in addition.

</details>
