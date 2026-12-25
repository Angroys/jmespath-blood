"""Lets the original's test suite, which imports `jmespath`, test this package instead."""
import importlib
import os
import sys

if os.environ.get("JMESPATH_IMPL") != "original":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    pkg = importlib.import_module("jmespath_blood")
    for name in list(sys.modules):
        if name.split(".")[0] == "jmespath_blood":
            sys.modules["jmespath" + name[len("jmespath_blood"):]] = sys.modules[name]
