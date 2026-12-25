# A Python session for the cells of one file. The desk starts it (server/modules/cells/session.ts); it needs nothing but Python.
# The owner's program must not notice it: their folder comes first on the path, and none of our names are in the way.
import os
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    kept, sys.pycache_prefix = sys.pycache_prefix, os.environ.pop("OCSR_CELLS_CACHE", None)
    sys.path[0] = here
    from ocsr_cells.session import Session

    sys.path[0] = os.getcwd()
    sys.pycache_prefix = kept
    sys.argv = [""]
    Session().serve()
