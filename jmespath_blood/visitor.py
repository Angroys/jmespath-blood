"""The interpreter classes. `TreeInterpreter` hands whole trees to the Blood library; a subclass goes node by node,
so that its own `visit_*` methods are called."""
import operator
from numbers import Number

from . import _native, functions
from .compat import string_type


class Options(object):
    """How to evaluate: the class for new dicts, and an object with the functions."""

    def __init__(self, dict_cls=None, custom_functions=None):
        self.dict_cls = dict_cls
        self.custom_functions = custom_functions


class _Expression(object):
    def __init__(self, expression, interpreter):
        self.expression = expression
        self.interpreter = interpreter

    def visit(self, node, *args, **kwargs):
        return self.interpreter.visit(node, *args, **kwargs)


class Visitor(object):
    def __init__(self):
        self._method_cache = {}

    def visit(self, node, *args, **kwargs):
        kind = node["type"]
        found = self._method_cache.get(kind)
        if found is None:
            found = self._method_cache[kind] = getattr(self, f"visit_{kind}", self.default_visit)
        return found(node, *args, **kwargs)

    def default_visit(self, node, *args, **kwargs):
        raise NotImplementedError("default_visit")


class TreeInterpreter(Visitor):
    COMPARATOR_FUNC = {"eq": _native.equals, "ne": lambda x, y: not _native.equals(x, y), "lt": operator.lt, "gt": operator.gt,
                       "lte": operator.le, "gte": operator.ge}
    _EQUALITY_OPS = ["eq", "ne"]
    MAP_TYPE = dict

    def __init__(self, options=None):
        super().__init__()
        self._options = options = Options() if options is None else options
        self._dict_cls = self.MAP_TYPE if options.dict_cls is None else options.dict_cls
        self._functions = functions.Functions() if options.custom_functions is None else options.custom_functions

    def visit(self, node, *args, **kwargs):
        if type(self) is TreeInterpreter and len(args) == 1 and not kwargs:
            result = _native.visit(self, node, args[0])
            if result is not NotImplemented:
                return result
        found = self._method_cache.get(node["type"])
        if found is None:
            return super().visit(node, *args, **kwargs)
        return found(node, *args, **kwargs)

    def default_visit(self, node, *args, **kwargs):
        raise NotImplementedError(node["type"])

    def _is_false(self, value):
        return _native.is_false(value)

    def _is_true(self, value):
        return not self._is_false(value)


def _visit_method(number, kind):
    def visit(self, node, value):
        return _native.step(self, number, node, value)
    visit.__name__ = f"visit_{kind}"
    visit.__qualname__ = f"TreeInterpreter.visit_{kind}"
    return visit


for _i, _kind in enumerate(_native.KINDS):
    setattr(TreeInterpreter, f"visit_{_kind}", _visit_method(_i, _kind))


class GraphvizVisitor(Visitor):
    def __init__(self):
        super().__init__()
        self._lines = []
        self._count = 1

    def visit(self, node, *args, **kwargs):
        return _native.dot_visit(self, node)

    def _visit(self, node, current):
        return _native.dot(self, node, current)


_native.bind("c_expression", _Expression)
_native.bind("c_interpreter", TreeInterpreter)
