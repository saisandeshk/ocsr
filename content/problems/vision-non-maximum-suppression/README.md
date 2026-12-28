---
name: vision-non-maximum-suppression
title: One face, twelve boxes (non-maximum suppression)
tags: [computer-vision, object-detection, greedy]
difficulty: Intermediate
---

## Statement

A detector looks at thousands of places in an image. Around a face there are a dozen of them from which the face can be seen well, and each reports it. You want one box, not twelve. *Non-maximum suppression* cleans up. It takes the box with the highest score and throws out all that overlap it strongly: they mean the same face. Of those that are left it takes the best again, and so on, until none is left.

- `nms(boxes, scores, iou_thresh)` returns the list of the kept indices, the best one first. `boxes` is $(N, 4)$ with the rows $(x_1, y_1, x_2, y_2)$, and `scores` is $(N,)$. A box is thrown out if its IoU with a kept one is *greater* than `iou_thresh`.
- `nms_per_class(boxes, scores, classes, iou_thresh)` does the same for a detector that knows several kinds of objects. `classes` is $(N,)$ with whole numbers. A person on a horse overlaps the horse, and both have to stay, so only boxes of the same class throw each other out. The kept indices of all classes come in one list, the best one first.

The starter brings `box_iou(a, b)` along, which gives a table with the [IoU](vision-box-iou) of every box of `a` with every box of `b`.

### Example

Three boxes in a row. Box 1 overlaps box 0 and is thrown out. Box 2 overlaps box 1, but that one is gone, so box 2 stays.

```python
boxes = np.array([[0, 0, 10, 10], [4, 0, 14, 10], [8, 0, 18, 10]])
scores = np.array([0.9, 0.8, 0.7])
print(box_iou(boxes, boxes).round(2))
print(nms(boxes, scores, iou_thresh=0.4))
print(nms_per_class(boxes, scores, np.array([0, 1, 0]), iou_thresh=0.4))
```

```text output
[[1.   0.43 0.11]
 [0.43 1.   0.43]
 [0.11 0.43 1.  ]]
[0, 2]
[0, 1, 2]
```

### Rules

- Among equal scores, the box with the lower index comes first.
- Only a box that is kept throws others out.
- The lists hold plain `int`. Without any box they are empty.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: who is still in the race?</summary>

Keep an array with the indices that are left, the best one first. In each round, the first one is kept. Which of the others stay in the array?

</details>

<details>
<summary>Hint 2: sort once</summary>

`np.argsort(-scores, kind="stable")` puts the best one first and leaves equal ones in their order. If you only ever take indices out, the rest stays sorted.

</details>

<details>
<summary>Hint 3: several classes</summary>

For each class, run `nms` on its own boxes. It answers with positions in *that* short list. How do you get back to the positions in the long one? And in which order do the kept ones of all classes come together at the end?

</details>

## Theory

### Why not throw out everything that overlaps a better box?

It sounds like the same rule, and it needs no loop: a box goes if *any* box with a higher score overlaps it. In the example, box 2 would go because of box 1. But box 1 is no answer itself. It was the second box on the first face, and the second face would be lost with it. So the decisions depend on each other, one after the other, and that is what the rounds are for.

### The threshold is a guess about the world

With a low threshold, two people who stand close together become one. With a high one, a single person is reported twice. No value is right for both, because the boxes alone cannot tell the cases apart.

## Explanation

The table with all IoUs is computed once. For 10,000 boxes it would have 100 million entries. Real programs first throw out everything with a score below, say, 0.05, and compute the overlaps of the kept box with the rest in each round.

There is a well-known trick for the classes: move all boxes of class $c$ by $c$ times the width of the image. Boxes of different classes then never overlap, and one call of `nms` is enough. `torchvision.ops.batched_nms` does this for small inputs. It loses a few digits of the coordinates.

*Soft-NMS* does not throw boxes out but lowers their scores, the more they overlap. Newer detectors such as DETR do without the cleaning. They are trained so that each object is reported once.

## Afterwards

<details>
<summary>Box B overlaps the better box A, and box C overlaps B but not A. Which are kept?</summary>

A and C. B is thrown out by A, and a box that is gone throws nobody out.

</details>

<details>
<summary>What do you risk with a low threshold, and what with a high one?</summary>

With a low one, two objects that stand close together become one. With a high one, the same object is reported several times.

</details>

<details>
<summary>Why is non-maximum suppression done for each class by itself?</summary>

A rider and a horse overlap strongly and are both right. Only boxes of the same class can mean the same object.

</details>
