"""Python runs this before a program of the desk, because its folder stands on PYTHONPATH. First comes the one that belongs
to this Python, if it has one: Ubuntu's, for example, sets what happens after an error."""
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
for finder in sys.meta_path:
    if getattr(finder, "__name__", "") == "PathFinder":
        own = finder.find_spec("sitecustomize", [p for p in sys.path if os.path.abspath(p) != here])
        if own and own.loader:
            import importlib.util

            module = sys.modules["sitecustomize"] = importlib.util.module_from_spec(own)
            own.loader.exec_module(module)
        break

if "OCSR_SHAPES" in os.environ:
    try:
        import ocsr_shapes

        ocsr_shapes.begin(os.environ["OCSR_SHAPES"], os.environ.get("OCSR_SHAPES_OF", ""))
    except Exception:
        pass
