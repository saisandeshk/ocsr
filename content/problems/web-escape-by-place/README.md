---
name: web-escape-by-place
title: The same name, escaped for the place where it stands (XSS)
tags: [web, security, html, parsing]
difficulty: Advanced
---

## Statement

A guest calls themselves `<b>Bo</b>`, and the name appears on the pages of all others. If the server puts it there as it is, the guest has written a piece of the page. With a script in place of the `<b>`, they act in the name of everybody who looks at it. This is *cross-site scripting*. The remedy is to escape the text, and the difficulty is that a page is made of several languages. What is harmless between two tags can be harmful in a link or in a script.

You write a small template engine that looks where a value stands before it puts it in. A template is text with places such as `{{name}}`.

- `place(before)` gets the template from its beginning to a `{{`, and says what comes there:
  - `"script"`: between `<script …>` and `</script>`.
  - `"url"`: at the very beginning of an attribute `href`, `src` or `action`.
  - `"part"`: later in such an attribute, as in `href="/search?q={{words}}"`.
  - `"html"`: in any other attribute in double quotes, or in the text between the tags.
- `escape(value, where)` returns the value as text for such a place:
  - `"html"`: `&`, `<`, `>`, `"` and `'` become `&amp;`, `&lt;`, `&gt;`, `&quot;` and `&#x27;`.
  - `"url"`: if the address has a scheme other than `http`, `https` or `mailto`, the result is `#`. Otherwise it is escaped as for `"html"`.
  - `"part"`: everything but letters, digits and `_.-~` is written with percent signs, as `urllib.parse.quote` does it with `safe=""`.
  - `"script"`: the value as JSON from `json.dumps`, in which `<`, `>` and `&` are written as `\u003c`, `\u003e` and `\u0026`.
- `render(template, values)` returns the template with all places filled, from a dictionary.

### Example

The same text at four places, and an address that is a program.

```python
template = """<p title="{{name}}">
{{name}}</p>
<a href="/find?q={{name}}">more</a>
<a href="{{home}}">home</a>
<script>greet({{name}});</script>"""
values = {"name": "</script>'Bo'&\"Co\"", "home": "javascript:greet()"}
print(render(template, values))
```

```text output
<p title="&lt;/script&gt;&#x27;Bo&#x27;&amp;&quot;Co&quot;">
&lt;/script&gt;&#x27;Bo&#x27;&amp;&quot;Co&quot;</p>
<a href="/find?q=%3C%2Fscript%3E%27Bo%27%26%22Co%22">more</a>
<a href="#">home</a>
<script>greet("\u003c/script\u003e'Bo'\u0026\"Co\"");</script>
```

### Rules

- A name in a template consists of letters, digits and `_`. A name that is missing in `values` raises a `KeyError`. A `{{` inside a value has no meaning and stays as it is.
- Templates come from yourself and are well formed: `<` and `>` stand only for tags, except inside a script, and all quotes in tags are double ones. Names of tags and attributes may have large letters.
- `place` raises a `ValueError` where no escaping helps: in a tag outside of the quotes (and right behind the `<`, where its name belongs), in an attribute whose name begins with `on`, and in `style`.
- An address has a scheme if a `:` comes before the first `/`, `?` or `#`. The scheme is what stands before it, in any mixture of large and small letters. Browsers skip some spaces and control characters here. So ignore all characters up to code 32, wherever they stand, when you look for the scheme.
- In a script, a place stands where a value belongs, and not between quotes. The value may be anything that JSON knows. At the other places, take `str(value)`.

### Hints

<details>
<summary>Hint 1: am I in a script?</summary>

Look for the last `<script` and the last `</script` before the place. Which of the two comes later? And has the opening tag ended yet?

</details>

<details>
<summary>Hint 2: am I in a tag, and in which attribute?</summary>

Outside of scripts, take everything from the last `<`. If there is a `>` in it, the tag is over. If not, count the double quotes: with an odd number, one is open. The word before the last `="` is the name of the attribute.

</details>

<details>
<summary>Hint 3: all places at once</summary>

`re.sub` accepts a function. It gets each match, and `match.start()` says where it begins in the *template*. If you replace one name after the other instead, what happens to a value that contains `{{home}}`?

</details>

## Theory

### One page, several readers

The browser reads a page in layers. The HTML reader finds the tags, and turns `&lt;` back into `<` in texts and attributes. What an attribute holds may go to a second reader: `href` goes to the one for addresses. What is between `<script>` tags goes to the JavaScript reader, and there the HTML reader does *not* turn anything back.

An escape is a promise to one reader. For a value in `href`, the text `javascript:greet()` has nothing in it that the HTML reader would mind. The second reader takes it as a program. For a value in a script, `&lt;` would be four strange letters.

The script has the most surprising trap. The HTML reader looks for the end of the script without understanding JavaScript. A `</script>` ends it, even in the middle of a string. So `<` has to disappear from the JSON, and `\u003c` means the same to JavaScript.

### Why to say no

Attributes such as `onclick` pass through two readers in a row, and `style` has a language of its own. One could escape for both. It is safer to have fewer places. An attribute without quotes ends at any space, and nearly every character would have to be escaped. So `place` refuses.

## Explanation

The decision of where a value stands comes from the template alone, never from the text that has been filled in so far. The template is yours, and the values are not. This is also why everything is filled in one pass.

The list for schemes says what is allowed. A list of what is forbidden would need `javascript`, `data`, `vbscript`, and whatever is invented next. And it would have to find `java` and `script` with a line break between them, since browsers remove it.

React, Vue and Jinja escape for HTML at every place, and that covers the two most frequent ones. They know nothing about the meaning of an attribute: an address with `javascript:` in an `href` was passed on by React until version 19. The template package of Go looks at the place as you do here, and its source is worth a visit.

A second line of defense is a *Content Security Policy*, a header in which the server says which scripts may run at all. It limits the damage when one place was forgotten.

## Afterwards

<details>
<summary>Why is it not enough to replace the characters `<`, `>`, `&` and quotes everywhere?</summary>

They matter to the HTML reader only. A link with `javascript:` contains none of them, and in a script the replaced characters are not turned back.

</details>

<details>
<summary>Why must `</script>` not appear in a string in a script?</summary>

The HTML reader ends the script there. It does not know that it is in the middle of a string.

</details>

<details>
<summary>When should a value be escaped: when it comes in, or when it goes out?</summary>

When it goes out. Only then does one know at which place it will stand, and each place needs something else.

</details>
