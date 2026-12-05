#!/usr/bin/env python3
"""Public compatibility entrypoint; implementation lives in sislabforge_runtime/configure_starship.py."""
import importlib
from pathlib import Path
import runpy
import sys

if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).resolve().parent / 'sislabforge_runtime/configure_starship.py'), run_name='__main__')
else:
    sys.modules[__name__] = importlib.import_module('sislabforge_runtime.configure_starship')
