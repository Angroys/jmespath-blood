"""The table of functions. Subclass `Functions` and decorate `_func_*` methods with `signature` to add your own."""
import json
import math

from . import _native, exceptions
from .compat import get_methods, string_type as STRING_TYPE

TYPES_MAP = _native.TYPES_MAP
REVERSE_TYPES_MAP = _native.REVERSE_TYPES_MAP


def signature(*arguments):
    """Marks a method as a function that takes these arguments."""
    def mark(func):
        func.signature = arguments
        return func
    return mark


class FunctionRegistry(type):
    def __init__(cls, name, bases, attrs):
        cls._populate_function_table()
        super().__init__(name, bases, attrs)

    def _populate_function_table(cls):
        cls.FUNCTION_TABLE = {
            name[len("_func_"):]: {"function": method, "signature": method.signature}
            for name, method in get_methods(cls)
            if name.startswith("_func_") and getattr(method, "signature", None) is not None}


def _builtin(number, name, variadic):
    if variadic:
        def func(self, *arguments):
            return _native.builtin(self, number, arguments)
    elif len(_native.SIGNATURES[number]) == 1:
        def func(self, arg):
            return _native.builtin(self, number, (arg,))
    else:
        def func(self, first, second):
            return _native.builtin(self, number, (first, second))
    func.__name__ = f"_func_{name}"
    func.__qualname__ = f"Functions._func_{name}"
    func.signature = _native.SIGNATURES[number]
    return func


class Functions(metaclass=FunctionRegistry):
    FUNCTION_TABLE = {}

    for _i, (_name, _, _variadic) in enumerate(_native.BUILTINS):
        locals()[f"_func_{_name}"] = _builtin(_i, _name, _variadic)
    del _i, _name, _variadic, _

    def call_function(self, function_name, resolved_args):
        return _native.fcall(self, function_name, resolved_args)

    def _validate_arguments(self, args, signature, function_name):
        return _native.validate(self, args, signature, function_name)

    def _type_check(self, actual, signature, function_name):
        return _native.type_check(self, actual, signature, function_name)

    def _type_check_single(self, current, types, function_name):
        return _native.type_check_single(self, current, types, function_name)

    def _get_allowed_pytypes(self, types):
        return _native.allowed(types)

    def _subtype_check(self, current, allowed_subtypes, types, function_name):
        return _native.subtype(current, allowed_subtypes, types, function_name)

    def _convert_to_jmespath_type(self, pyobject):
        return TYPES_MAP.get(pyobject, "unknown")

    def _create_key_func(self, expref, allowed_types, function_name):
        return lambda x: _native.key(self, expref, allowed_types, function_name, x)


_native.bind("c_functions", Functions)
