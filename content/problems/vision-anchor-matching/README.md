---
name: vision-anchor-matching
title: Which box learns which object? (anchor matching)
tags: [computer-vision, object-detection, training]
difficulty: Intermediate
---

## Statement

20,000 [anchors](vision-anchor-generation) lie over an image, and it shows two dogs. For training, each anchor needs to be told what is right: "you are the first dog", "you are the second", or "there is nothing in you". The overlap with the dogs decides, measured as [IoU](vision-box-iou).

Write `match_anchors(anchors, gt_boxes, pos_thresh, neg_thresh)`. `anchors` is $(A, 4)$, and `gt_boxes` $(G, 4)$ holds the objects, all as $(x_1, y_1, x_2, y_2)$. Return $(A,)$ whole numbers: the index of the object that the anchor learns, `-1` for background, or `-2` for anchors that are left out of the training.

For each anchor, take the object that it overlaps most.

1. If this IoU is at least `pos_thresh`, the anchor learns this object.
2. If it is below `neg_thresh`, the anchor is background.
3. In between, nobody can say what is right. The anchor is left out.

An object of an odd shape might come away empty: no anchor reaches the threshold. So there is one more step at the end. Each object claims the anchor that overlaps *it* most, whatever the three rules have said about this anchor.

The starter brings `box_iou(a, b)` along, which returns a table $(N, M)$.

### Example

The first object fits well. The second one is long and thin, and its best overlap is 0.32. It gets this anchor all the same.

```python
anchors = np.array([[0, 0, 10, 10], [0, 0, 10, 6], [30, 0, 40, 10],
                    [40, 0, 50, 10], [70, 0, 80, 10]])
gt = np.array([[0, 0, 10, 9], [28, 3, 44, 7]])
print(box_iou(anchors, gt).round(2))
print(match_anchors(anchors, gt, pos_thresh=0.7, neg_thresh=0.3))
```

```text output
[[0.9  0.  ]
 [0.67 0.  ]
 [0.   0.32]
 [0.   0.11]
 [0.   0.  ]]
[ 0 -2  1 -1 -1]
```

### Rules

- If an anchor overlaps two objects equally, the one with the lower index counts. If an object has several equally good anchors, it claims the one with the lower index.
- An object that no anchor touches claims none.
- If two objects claim the same anchor, the one with the higher index gets it.
- Without any object, all anchors are background.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one table, read twice</summary>

`iou` has a row for each anchor and a column for each object. Which axis do you go along for "the best object of this anchor", and which for "the best anchor of this object"?

</details>

<details>
<summary>Hint 2: the order of the steps</summary>

Begin with an array full of `-2`. Write the background into it, then the good ones. What the objects claim comes last, because it overrules the rest.

</details>

<details>
<summary>Hint 3: no object</summary>

`argmax` along an axis of length 0 raises an error. Answer this case before you look for anything.

</details>

## Theory

### Why leave some out?

An anchor with an IoU of 0.5 shows half a dog. If it has to say "background", the network learns that half a dog is nothing. If it has to say "dog", it learns that half a dog is enough, and will report many boxes that lie badly. The loss leaves such anchors out, and the network may say there what it likes.

### Nearly everything is background

Of 20,000 anchors, perhaps 20 learn a dog, and 15,000 learn "nothing". A network that always says "nothing" is right in 99.9% of the cases. So one either draws a small sample with, say, 128 of each kind, or lowers the weight of the examples that the network is sure about already. The second is the *focal loss*.

## Explanation

The two readings of the table answer different questions. "The best object for this anchor" makes sure that no anchor learns something that it hardly shows. "The best anchor for this object" makes sure that no object is forgotten. In the example, the second object has a best IoU of 0.32, and without the last step the network would never hear of it. It would even learn that nothing is there if `neg_thresh` were 0.4.

The claim needs the condition that the overlap is above 0. For an object that no anchor touches, `argmax` over a column of zeros answers 0, and the first anchor in the corner of the image would have to learn an object at the other end.

In torchvision this is the `Matcher`, with `allow_low_quality_matches=True` for the last step. Newer detectors choose the pairs by how well the *network* does with them so far, or solve an assignment problem so that each object gets exactly one box.

## Afterwards

<details>
<summary>What do the three kinds of anchors learn?</summary>

With much overlap, the object. With little, that nothing is there. In between, nothing: they are left out of the loss, because both answers would be half wrong.

</details>

<details>
<summary>Why may each object claim its best anchor in the end?</summary>

Objects with an odd shape or size reach the threshold with no anchor. Without the claim, the network would never learn them.

</details>

<details>
<summary>What is the trouble with 20 good anchors and 15,000 that are background?</summary>

Always saying "nothing" is right nearly every time, so the loss hardly pushes the network to find anything. One draws a balanced sample or lowers the weight of the sure cases.

</details>
