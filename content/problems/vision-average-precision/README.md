---
name: vision-average-precision
title: The second box on the same cat is a mistake (average precision of a detector)
tags: [computer-vision, object-detection, evaluation]
difficulty: Advanced
---

## Statement

A detector returns a list of boxes with scores. Some lie on a cat, some beside it, and some cats have two. How good is the list, in one number? This number is the *average precision*, the AP in every table of a paper on detection. It takes two steps.

**Which boxes are hits?** `mark_hits(boxes, scores, gt_boxes, iou_thresh=0.5)` goes through the boxes from the highest score to the lowest. Each box looks at the object with which it has the largest [IoU](vision-box-iou). If this IoU is at least `iou_thresh`, and no box before it has taken the object, the box is a hit and takes it. Otherwise it is a false alarm. Return an array of `bool`, $(N,)$, in the order in which the boxes were passed in.

**How good is the list?** `average_precision(scores, is_tp, n_gt)` takes the scores, these hits, and the number of objects that there are. Go down the list from the highest score. After each box, there are two numbers so far:

$$\text{precision} = \frac{\text{hits}}{\text{boxes}}, \qquad \text{recall} = \frac{\text{hits}}{n_\text{gt}}$$

Each hit counts with the best precision that is reached there *or further down* the list. AP is the sum of these over all hits, divided by $n_\text{gt}$. Return a `float`.

`boxes` is $(N, 4)$, `gt_boxes` is $(G, 4)$, `scores` is $(N,)$. The starter brings `box_iou(a, b)` along.

### Example

Two cats and four boxes. The second box lies well, but on a cat that has been found already.

```python
cats = np.array([[0, 0, 10, 10], [20, 0, 30, 10]])
boxes = np.array([[0, 0, 10, 9], [1, 0, 10, 10], [21, 0, 30, 10], [50, 0, 60, 10]])
scores = np.array([0.9, 0.8, 0.7, 0.6])
hits = mark_hits(boxes, scores, cats)
print(hits)
print(round(average_precision(scores, hits, n_gt=2), 3))
print(round(average_precision(scores, hits, n_gt=4), 3))
```

```text output
[ True False  True False]
0.833
0.417
```

The precision is 1 at the first hit and 2/3 at the second. With two more cats that nobody has found, the same list is worth half as much.

### Rules

- Among equal scores, the box that was passed in first comes first. Among equal IoUs, the object with the lower index counts.
- A box whose best object is taken is a false alarm. It does not look for a second-best one.
- Without objects, no box is a hit. Without boxes, AP is 0. `n_gt` is at least 1.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the best object of each box</summary>

The table from `box_iou` has a row for each box. `argmax` along the right axis gives the best object, and a set or an array of `bool` remembers which objects are taken.

</details>

<details>
<summary>Hint 2: two running sums</summary>

Sort the hits by score. `np.cumsum` of them counts the hits so far, and `np.arange(1, n + 1)` the boxes so far.

</details>

<details>
<summary>Hint 3: the best precision from here on</summary>

It is a running maximum from the end to the front. `np.maximum.accumulate` runs from the front to the end. What do you do before and after?

</details>

## Theory

### Why the best precision further down?

Suppose the third place of a list is a false alarm and the fourth a hit. The precision falls to 2/3 and rises to 3/4. The curve of precision against recall has teeth. Someone who wants to find three objects would go down to the fourth place anyway, and has 3/4 there. So the smaller value in the tooth is nothing that anybody has to accept, and one fills the tooth.

### What the number punishes

- An object that is never found: the sum has one term less, and it is divided by all objects.
- A false alarm high in the list: it lowers the precision of every hit below it.
- A false alarm at the end, below the last hit: it costs nothing. A detector may add as many unsure boxes as it likes there. That is why the lists in competitions are long.

## Explanation

The order of the boxes decides who gets the object. The box with the highest score takes it, even if a later one lies better. This is what makes [non-maximum suppression](vision-non-maximum-suppression) worth its work: each box too many on the same cat is a false alarm.

This is the rule of the Pascal VOC competition. COCO differs in one point: a box whose best object is taken may take another one that it overlaps enough. COCO also computes AP for ten thresholds from 0.5 to 0.95 and takes the mean, so that boxes that lie exactly are worth more. If a paper reports "AP 45" and another one "AP50 65", they cannot be compared.

For a set of images, the hits are marked image by image. Then all boxes of all images go into *one* list, sorted by score. *mAP* is the mean of AP over the classes.

Compared with the [average precision of a ranking](evaluation-classification-average-precision), two things differ: objects that are missing from the list count, and the teeth are filled.

## Afterwards

<details>
<summary>Two boxes lie well on the same object. How are they counted?</summary>

The one with the higher score is a hit. The other one is a false alarm.

</details>

<details>
<summary>What happens to AP if a detector adds a hundred very unsure, wrong boxes at the end of its list?</summary>

Nothing. The precision of the hits above them does not change.

</details>

<details>
<summary>A detector finds half of the objects, and none of its boxes is wrong. What is its AP?</summary>

0.5. Each hit counts with precision 1, and the sum is divided by the number of all objects.

</details>
