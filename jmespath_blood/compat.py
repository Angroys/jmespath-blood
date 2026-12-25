"""Names the original keeps for old Python versions."""
import inspect
import sys
from itertools import zip_longest

text_type = string_type = str


def with_str_method(cls):
    return cls


def with_repr_method(cls):
    return cls


def get_methods(cls):
    """Yields `(name, function)` for the functions of a class."""
    yield from inspect.getmembers(cls, inspect.isfunction)
