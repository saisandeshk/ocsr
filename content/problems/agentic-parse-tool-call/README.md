---
name: agentic-parse-tool-call
title: Find the call in the chatter
tags: [agents, parsing]
difficulty: Intermediate
---

## Statement

An agent asks its model for a tool call in JSON. The model writes: *Sure! I will look that up for you.* Then comes a code fence, the call, and a friendly goodbye. A program that hands the whole reply to `json.loads` fails nearly every time. So it has to find the call in the text.

Write `parse_tool_call(text)`. A call is a JSON object that has a text under `"name"` and an object under `"arguments"`. Return the pair `(name, arguments)` of the first call in the text. If there is none, raise a `ValueError`.

- The text may hold other JSON objects before the call. They are skipped.
- Some models write the arguments as a *text* that contains JSON, as in `"arguments": "{\"city\": \"Rome\"}"`. Unpack this one too. If the text is not a JSON object, it is no call.

### Example

```python
reply = """Sure! The format is {"name": ..., "arguments": {...}}, so here it is:

{"name": "weather", "arguments": {"city": "Rome", "note": "with } and {"}}

Anything else?"""
print(parse_tool_call(reply))
```

```text output
('weather', {'city': 'Rome', 'note': 'with } and {'})
```

### Rules

- A call can stand anywhere, also inside of another object: in `{"calls": [{"name": …}]}`, it is the inner one.
- Braces inside of texts must not confuse the search, as in the example.
- The time must not explode for a long reply without any call.

### Hints

<details>
<summary>Hint 1: no counting of braces</summary>

Whoever counts opening and closing braces trips over those that stand in a text. Python's own JSON reader knows all these rules. It only has to be told where to begin.

</details>

<details>
<summary>Hint 2: beginning in the middle</summary>

`json.JSONDecoder().raw_decode(text, i)` reads one JSON value that begins at place `i`, and does not mind what comes after it. If there is none, it raises a `ValueError`. Which places are worth trying?

</details>

<details>
<summary>Hint 3: the next place</summary>

An object that is not a call may contain one. So go on with the next brace, not with the end of the object.

</details>

## Theory

### Be generous in reading, strict in what counts

Two decisions meet here. *Where* the call stands and what is around it does not matter, so the function accepts everything. *What* is a call is fixed: a name that is a text and arguments that are an object. A guess such as "it probably meant this" would run a tool with wrong arguments, and nobody would notice.

If nothing fits, the error goes back to the model as the next message: "No tool call found. Reply with one JSON object that has a name and arguments." In most cases, the second try is right.

## Explanation

The solution goes from brace to brace with `str.find`, tries to read an object there, and looks at what it got. `raw_decode` deals with nested objects, escaped quotes and braces in texts.

Regular expressions such as `\{.*\}` are the usual first try. With "greedy", they take everything from the first brace to the last one. Without it, they stop at the first closing brace, which is that of the arguments.

A better way than finding the call is to make sure that there is nothing else. Many servers can force a model to write only what fits a grammar. The check of the content is needed even then.

## Afterwards

<details>
<summary>Why is a regular expression a bad tool to cut a JSON object out of a text?</summary>

Objects can be nested and texts can contain braces. A regular expression cannot tell which closing brace belongs to which opening one.

</details>

<details>
<summary>The model's reply contains no valid call. What should an agent do?</summary>

Send a clear message back that says what was missing, and let the model try again, a limited number of times. Never guess what it could have meant.

</details>
