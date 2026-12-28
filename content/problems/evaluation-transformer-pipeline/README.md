---
name: evaluation-transformer-pipeline
title: A pipeline that cannot leak
tags: [machine-learning, preprocessing, classes, data-leakage]
difficulty: Intermediate
---

## Statement

Between the raw table and the model there are several steps: fill the gaps, scale the columns, choose some of them. Each step learns something from the training rows, and each has to be applied to new rows in the same way and in the same order. If you do this by hand, one step is forgotten at some point, or learns from the wrong rows. So put all of them into one object that behaves like a single model.

Every step has two methods: `fit(X, y)`, which learns, and `transform(X)`, which returns a new table. The last step is a model, with `fit(X, y)` and `predict(X)`.

Write the class `Pipeline`.

- `Pipeline(steps)` takes the list of steps, the last of them a model.
- `fit(X, y)` lets each step learn from the output of the one before it, and the model from the output of the last step. It returns the pipeline itself.
- `predict(X)` sends new rows through all steps, *without any learning*, and returns what the model says.

```text
fit      X, y --> scale.fit, transform --> choose.fit, transform --> model.fit
predict  X    --> scale.transform      --> choose.transform      --> model.predict
```

### Example

```python
class Center:
    def fit(self, X, y=None):
        self.mean = X.mean(axis=0)
        return self
    def transform(self, X):
        return X - self.mean

class Above:
    """Says 1 if the first column is above 0."""
    def fit(self, X, y):
        return self
    def predict(self, X):
        return (X[:, 0] > 0).astype(int)

pipe = Pipeline([Center(), Above()]).fit(np.array([[1.0], [3.0]]), np.array([0, 1]))
print(pipe.predict(np.array([[1.5], [2.5], [100.0]])))
```

```text output
[0 1 1]
```

### Rules

- Each step learns once in `fit`, from the training rows as they come out of the steps before it.
- `predict` calls no `fit` at all.
- Do not call a method `fit_transform`: the steps need not have one.
- A pipeline can have only a model and no other steps. The list that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: a table that is passed on</summary>

In `fit`, a variable holds the table as it is at the moment. After a step has learned from it, it is replaced by what the step makes of it.

</details>

<details>
<summary>Hint 2: the last one is different</summary>

`*before, model = steps` takes the last element off a list.

</details>

## Theory

### Why it protects you

Cross-validation trains a model several times, on different parts of the data. If the scaling was done *before*, on all rows, it has seen every test part, and no care in the loop can undo it. If the scaling is inside of the object that is trained, each round learns its own, from its own training rows. Whoever passes the whole pipeline to the cross-validation cannot make the mistake any more.

This is a pattern in general: a rule that people have to remember will be broken. An object that has only one way to be used is better.

### One interface for all

The pipeline does not know what its steps do. It relies on two method names, and everything that has them fits. The pipeline itself has `fit` and `predict`, so it is a model, and it can stand wherever a model can: in a [search for the best parameters](evaluation-grid-search), or as the last step of another pipeline.

## Explanation

`fit` and `predict` go through the same steps, and the only difference is the `fit` of each. This is what makes it impossible that training and use drift apart, a mistake that has a name of its own: *training-serving skew*.

`return self` from `fit` allows one to write `Pipeline([...]).fit(X, y)` in one line.

In scikit-learn: `make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression())`. Saved as a whole with `joblib`, it contains everything that was learned. In the production system there is one call, `predict`, and nobody has to remember which mean was used half a year ago.

## Afterwards

<details>
<summary>Why should scaling be part of the model that you cross-validate?</summary>

In each round it then learns only from the training rows of that round. Scaled beforehand, the test rows would have taken part.

</details>

<details>
<summary>What does a pipeline do in `predict` that is different from `fit`?</summary>

The steps are the same, in the same order, but none of them learns anything.

</details>
