import html
import json
import re
from urllib.parse import quote

LINKS = {"href", "src", "action"}
SCHEMES = {"http", "https", "mailto"}


def place(before: str) -> str:
    """What comes after this beginning of a template:
    "html", "url", "part" or "script"."""
    before = before.lower()
    script = before.rfind("<script")
    if script > before.rfind("</script") and ">" in before[script:]:
        return "script"
    tag = before[before.rfind("<") :] if "<" in before else ">"
    if ">" in tag:
        return "html"
    if tag.count('"') % 2 == 0:
        raise ValueError("a value in a tag has to stand in quotes")
    name, so_far = re.search(r'([^\s"=]+)="([^"]*)$', tag).groups()
    if name.startswith("on") or name == "style":
        raise ValueError(f"no value can be put into {name}")
    if name not in LINKS:
        return "html"
    return "part" if so_far else "url"


def escape(value, where: str) -> str:
    """The value as text that does no harm at such a place."""
    if where == "script":
        text = json.dumps(value)
        for c in "<>&":
            text = text.replace(c, f"\\u{ord(c):04x}")
        return text
    if where == "part":
        return quote(str(value), safe="")
    if where == "url":
        start = re.split("[/?#]", re.sub(r"[\x00-\x20]", "", str(value)))[0]
        if ":" in start and start.split(":")[0].lower() not in SCHEMES:
            return "#"
    return html.escape(str(value))


def render(template: str, values: dict) -> str:
    """The template with each {{name}} replaced by its value,
    escaped for the place where it stands."""
    return re.sub(
        r"\{\{(\w+)\}\}",
        lambda m: escape(values[m[1]], place(template[: m.start()])),
        template,
    )
