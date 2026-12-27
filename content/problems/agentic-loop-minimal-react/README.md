---
name: agentic-loop-minimal-react
title: "The loop that makes an agent"
tags: [agents, tools, llm]
difficulty: Intermediate
---

## Statement

A language model can only write text. An agent is a loop around it. The model writes a thought and names an action, your program carries the action out with one of its tools, and the result, the observation, goes into the text for the next call. This goes on until the model names the action `"finish"`. The pattern is called ReAct, for reason and act.

```text
        ┌──────────── trace so far ────────────┐
        ▼                                      │
      model ──▶ thought, action, input ──▶ tool ──▶ observation
        │
        └──▶ finish, answer
```

Every step is a tuple `(thought, action, action_input, observation)` of texts, and the list of the steps is the trace.

- `run_react_loop(steps, observations, max_steps)` replays a recorded run without a model. `steps` is a list of `(thought, action, action_input)`. The observation of a step is found in the dict `observations` under `(action, action_input)`. If it is missing there, it is `"NO_OBSERVATION_FOUND"`.
- `call_tool(tools, action, action_input)` carries out one action for real. `tools` is a dict from names to functions that take one text. It returns the result as a text, whatever happens.
- `run_agent(model, tools, max_steps)` is the live loop. `model(trace)` gets all steps so far and returns the next `(thought, action, action_input)`.

Both loops return the trace.

### Example

The model makes a typo. The tool fails, the model reads why, and corrects itself. If the program had stopped at the error, the model would never have seen it.

```python
def model(trace):
    if not trace:
        return "I look it up.", "population", "Olso"
    last = trace[-1][3]
    if last.startswith("ERROR"):
        return "That was a typo.", "population", "Oslo"
    return "Now I know it.", "finish", last

tools = {"population": lambda city: {"Oslo": 700_000}[city]}
for step in run_agent(model, tools, max_steps=5):
    print(step)
print(call_tool(tools, "weather", "Oslo"))
```

```text output
('I look it up.', 'population', 'Olso', "ERROR: KeyError: 'Olso'")
('That was a typo.', 'population', 'Oslo', '700000')
('Now I know it.', 'finish', '700000', '')
ERROR: no tool weather, there are: population
```

### Rules

- `"finish"` ends the loop. Its step is in the trace, with an empty observation, and it is never looked up or called.
- The trace never has more than `max_steps` steps, and the model is never called more often.
- An exception in a tool becomes `"ERROR: "`, the name of its class, `": "` and its message. An unknown tool becomes `"ERROR: no tool weather, there are: population"`, with all names in the order of the dict, joined by `", "`.
- Only an `Exception` is caught. Ctrl+C still stops the program.

### Hints

<details>
<summary>Hint 1: two ways out</summary>

The loop ends when the model is finished, or when it has used up its steps. In which of the two cases is the last step a `"finish"`?

</details>

<details>
<summary>Hint 2: an error is news</summary>

Who can do something about a tool that has failed: your program, or the model? Then what does the error have to become?

</details>

<details>
<summary>Hint 3: the class of an exception</summary>

`except Exception as error` gives you the exception. `type(error).__name__` is the name of its class, and `str(error)` its message.

</details>

## Explanation

The step limit is part of the loop's condition, so it is checked before the model is called. A check at the end of the loop is fine too, until somebody passes 0.

`call_tool` never raises, and that is the most useful line of an agent. The model names tools that do not exist, writes broken input, asks for files that are gone. With the reason in front of it, it often repairs this in the next step. The names of the existing tools are in the message for the same purpose.

The replay is worth having next to the live loop. A recorded trace can be run again in a test, without cost and with the same result each time.

In real programs the model does not write free text that has to be taken apart. The provider's interface has fields for tool calls, with arguments as JSON that fits a schema, and several calls can come in one step. The loop around it is the same one.

## Afterwards

<details>
<summary>What are the parts of one step of an agent?</summary>

The model writes a thought and an action with its input. The program carries it out and appends the observation. The next call reads all of it.

</details>

<details>
<summary>A tool raises an exception. What does the agent do with it?</summary>

It turns it into an observation, with the reason. The model reads it and can try something else.

</details>

<details>
<summary>Why does an agent need a limit for its steps?</summary>

The model decides when it is finished, and it may never do so.

</details>
