import html
import json
import re
from urllib.parse import quote


def place(before: str) -> str:
    """What comes after this beginning of a template:
    "html", "url", "part" or "script"."""
    ...


def escape(value, where: str) -> str:
    """The value as text that does no harm at such a place."""
    ...


def render(template: str, values: dict) -> str:
    """The template with each {{name}} replaced by its value,
    escaped for the place where it stands."""
    ...
