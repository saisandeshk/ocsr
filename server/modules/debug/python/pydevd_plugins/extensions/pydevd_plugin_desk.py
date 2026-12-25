"""An object whose class does not say what it looks like is shown by its fields: Account(owner='ann', balance=10)."""
import reprlib

from _pydevd_bundle.pydevd_extension_api import StrPresentationProvider


def plain(kind):
    return kind.__repr__ is object.__repr__ and kind.__str__ is object.__str__


def brief(value):
    kind = type(value)
    return kind.__name__ + "(…)" if plain(kind) else reprlib.repr(value)


class Fields:
    def can_provide(self, type_object, type_name):
        return plain(type_object)

    def get_str(self, val):
        fields = getattr(val, "__dict__", None)
        if not fields:
            return None
        shown = [f"{name}={brief(value)}" for name, value in list(fields.items())[:8]]
        return f"{type(val).__name__}({', '.join(shown + ['…'] * (len(fields) > 8))})"


StrPresentationProvider.register(Fields)
