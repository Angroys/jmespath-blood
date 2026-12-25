"""JMESPath with the lexer, parser and evaluator written in Blood. Same API as jmespath 1.1.0."""
from . import parser, visitor
from ._native import search as _search
from .visitor import Options

__version__ = "1.1.0"


def compile(expression):
    """The parsed expression, for repeated use."""
    return parser.Parser().parse(expression)


def search(expression, data, options=None):
    """The part of `data` that the expression selects."""
    return _search(expression, data, options)
