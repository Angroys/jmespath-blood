"""Loads the Blood library and turns its exports into Python built-in functions.

The library works on Python objects directly. It gets the interpreter's C API as a table of addresses
that sits in the data of a bytes object, which every function receives as its `self`.
"""
import builtins
import ctypes as C
import functools
import json
import math
import numbers
import os
import sys
import sysconfig

if sys.implementation.name != "cpython" or C.sizeof(C.c_void_p) != 8 or sys.version_info < (3, 11) \
        or sys.platform != "darwin":
    raise ImportError("jmespath-blood needs 64-bit CPython 3.11 or later on macOS")
if sysconfig.get_config_var("Py_GIL_DISABLED") or bytes.__basicsize__ != 33:
    raise ImportError("jmespath-blood does not support this build of CPython (free-threaded or debug)")

from . import exceptions as _exc

FUNCTIONS = """
incref=Py_IncRef decref=Py_DecRef err_occurred=PyErr_Occurred err_clear=PyErr_Clear err_matches=PyErr_ExceptionMatches
err_set=PyErr_SetObject err_fetch=PyErr_Fetch err_norm=PyErr_NormalizeException err_warn=PyErr_WarnEx
get_limit=Py_GetRecursionLimit get_attr=PyObject_GetAttr set_attr=PyObject_SetAttr get_item=PyObject_GetItem
set_item=PyObject_SetItem is_instance=PyObject_IsInstance is_true=PyObject_IsTrue cmp=PyObject_RichCompare
cmp_bool=PyObject_RichCompareBool size=PyObject_Size repr=PyObject_Repr iter=PyObject_GetIter iter_next=PyIter_Next
call0=PyObject_CallNoArgs call1=PyObject_CallOneArg vcall=PyObject_Vectorcall call=PyObject_Call contains=PySequence_Contains
seq_list=PySequence_List type_new=PyType_GenericNew
list_new=PyList_New list_append=PyList_Append list_tuple=PyList_AsTuple list_sort=PyList_Sort list_reverse=PyList_Reverse
tuple_new=PyTuple_New tuple_set=PyTuple_SetItem slice_new=PySlice_New
dict_new=PyDict_New dict_get=PyDict_GetItemWithError dict_set=PyDict_SetItem dict_del=PyDict_DelItem dict_next=PyDict_Next
dict_keys=PyDict_Keys dict_values=PyDict_Values dict_update=PyDict_Update
long_as=PyLong_AsLongLongAndOverflow long_from=PyLong_FromLongLong long_double=PyLong_FromDouble long_str=PyLong_FromUnicodeObject
float_as=PyFloat_AsDouble num_abs=PyNumber_Absolute num_div=PyNumber_TrueDivide num_long=PyNumber_Long num_float=PyNumber_Float
str_ucs4=PyUnicode_AsUCS4Copy str_utf8=PyUnicode_AsUTF8AndSize str_len=PyUnicode_GetLength str_sub=PyUnicode_Substring
str_replace=PyUnicode_Replace str_find=PyUnicode_Find str_format=PyUnicode_Format str_concat=PyUnicode_Concat str_of=PyObject_Str
str_join=PyUnicode_Join str_tail=PyUnicode_Tailmatch str_new=PyUnicode_FromStringAndSize str_append=PyUnicode_Append
bytes_new=PyBytes_FromStringAndSize mem_free=PyMem_Free cfunc=PyCFunction_NewEx
c_memset=memset thread_self=pthread_self thread_top=pthread_get_stackaddr_np thread_size=pthread_get_stacksize_np
"""

# Objects the library compares with, calls or returns. The last ones are filled in by the modules that define them.
OBJECTS = """
tup_items pull_def t_dict t_list t_str t_int t_float t_bool t_none t_tuple none true_ false_ not_impl zero zero_one
number empty_str empty_list empty_dict f_loads f_dumps f_sum f_sorted f_reversed f_ceil f_floor kw_key
e_attribute e_index e_key e_value e_type e_recursion e_runtime e_not_impl e_warning
x_lexer x_parse x_incomplete x_empty x_type x_arity x_variadic x_unknown
kinds kind_ids tok_types tok_vals cmp_names cmp_ids cmp_types fn_names fn_ids fn_sigs type_masks types_map reverse_types
s_type s_children s_value s_start s_end s_get s_values s_keys s_name s_visit s_expression s_set_expression s_parsed s_prog
s_dict_cls s_custom s_dict_cls_ s_functions s_call_function s_table s_function s_signature s_validate s_cmp_func s_eq_ops
s_is_true s_is_false s_map_type s_cache s_max_size s_lstrip s_startswith s_endswith s_types s_variadic s_unknown
s_lines s_count s_visit_ s_type_check s_type_check_single s_subtype_check s_allowed s_convert s_update s_extend
s_number s_string s_boolean s_array s_object s_null s_colon s_bs_tick s_tick s_bs_quote s_quote s_dquote s_dash s_dot_open s_dot_close
m_unknown_tok m_unknown_tok_q m_unknown_eq m_unclosed m_bad_token m_deprecated m_invalid m_syntax m_unexpected m_expecting
m_quoted_fn m_bad_fn m_unknown_fn m_recursion m_dict_changed m_args m_dot_node m_dot_edge m_two
l_dot l_key l_num_str l_str_num l_num l_str
c_result c_parser c_expression c_interpreter c_functions
"""

KINDS = ("comparator current expref function_expression field filter_projection flatten identity index index_expression "
         "key_val_pair literal multi_select_dict multi_select_list or_expression and_expression not_expression pipe "
         "projection subexpression slice value_projection").split()
TOKENS = [("eof", 0, ""), ("unquoted_identifier", 0, ""), ("quoted_identifier", 0, ""), ("literal", 0, ""),
          ("rbracket", 0, "]"), ("rparen", 0, ")"), ("comma", 0, ","), ("rbrace", 0, "}"), ("number", 0, ""),
          ("current", 0, "@"), ("expref", 0, "&"), ("colon", 0, ":"), ("pipe", 1, "|"), ("or", 2, "||"),
          ("and", 3, "&&"), ("eq", 5, "=="), ("gt", 5, ">"), ("lt", 5, "<"), ("gte", 5, ">="), ("lte", 5, "<="),
          ("ne", 5, "!="), ("flatten", 9, "[]"), ("star", 20, "*"), ("filter", 21, "[?"), ("dot", 40, "."),
          ("not", 45, "!"), ("lbrace", 50, "{"), ("lbracket", 55, "["), ("lparen", 60, "(")]
COMPARATORS = ["eq", "ne", "lt", "gt", "lte", "gte"]

# Function name, parameter types ("..." repeats the last one). The order is the library's function number.
BUILTINS = [(n, [t.split(",") if t else [] for t in s.split("/")], v) for n, s, v in [
    ("abs", "number", False), ("avg", "array-number", False), ("not_null", "", True), ("to_array", "", False),
    ("to_string", "", False), ("to_number", "", False), ("contains", "array,string/", False),
    ("length", "string,array,object", False), ("ends_with", "string/string", False),
    ("starts_with", "string/string", False), ("reverse", "array,string", False), ("ceil", "number", False),
    ("floor", "number", False), ("join", "string/array-string", False), ("map", "expref/array", False),
    ("max", "array-number,array-string", False), ("merge", "object", True), ("min", "array-number,array-string", False),
    ("sort", "array-string,array-number", False), ("sum", "array-number", False), ("keys", "object", False),
    ("values", "object", False), ("type", "", False), ("sort_by", "array/expref", False),
    ("min_by", "array/expref", False), ("max_by", "array/expref", False)]]
SIGNATURES = tuple(
    tuple(dict({"types": t}, **({"variadic": True} if v and i == len(s) - 1 else {})) for i, t in enumerate(s))
    for _, s, v in BUILTINS)

TYPES_MAP = {"bool": "boolean", "list": "array", "dict": "object", "NoneType": "null", "unicode": "string",
             "str": "string", "float": "number", "int": "number", "long": "number", "OrderedDict": "object",
             "_Projection": "array", "_Expression": "expref"}
REVERSE_TYPES_MAP = {"boolean": ("bool",), "array": ("list", "_Projection"), "object": ("dict", "OrderedDict"),
                     "null": ("NoneType",), "string": ("unicode", "str"), "number": ("float", "int", "long"),
                     "expref": ("_Expression",)}
_MASKS = {"string": 1, "array": 2, "object": 4, "number": 8, "expref": 16, "boolean": 32, "null": 64}

_objects = {
    "t_dict": dict, "t_list": list, "t_str": str, "t_int": int, "t_float": float, "t_bool": bool,
    "t_none": type(None), "t_tuple": tuple, "none": None, "true_": True, "false_": False, "not_impl": NotImplemented,
    "zero": 0, "zero_one": (0, 1), "number": numbers.Number, "empty_str": "", "empty_list": [], "empty_dict": {},
    "f_loads": json.loads, "f_dumps": functools.partial(json.dumps, separators=(",", ":"), default=str),
    "f_sum": builtins.sum, "f_sorted": builtins.sorted, "f_reversed": builtins.reversed,
    "f_ceil": math.ceil, "f_floor": math.floor, "kw_key": ("key",),
    "e_attribute": AttributeError, "e_index": IndexError, "e_key": KeyError, "e_value": ValueError,
    "e_type": TypeError, "e_recursion": RecursionError, "e_runtime": RuntimeError,
    "e_not_impl": NotImplementedError, "e_warning": PendingDeprecationWarning,
    "x_lexer": _exc.LexerError, "x_parse": _exc.ParseError, "x_incomplete": _exc.IncompleteExpressionError,
    "x_empty": _exc.EmptyExpressionError, "x_type": _exc.JMESPathTypeError, "x_arity": _exc.ArityError,
    "x_variadic": _exc.VariadictArityError, "x_unknown": _exc.UnknownFunctionError,
    "kinds": tuple(KINDS), "kind_ids": {k: i for i, k in enumerate(KINDS)},
    "tok_types": tuple(t[0] for t in TOKENS), "tok_vals": tuple(t[2] for t in TOKENS),
    "cmp_names": tuple(COMPARATORS), "cmp_ids": {k: i for i, k in enumerate(COMPARATORS)},
    "cmp_types": ["quoted_identifier", "unquoted_identifier"],
    "fn_names": tuple(b[0] for b in BUILTINS), "fn_ids": {b[0]: i for i, b in enumerate(BUILTINS)},
    "fn_sigs": SIGNATURES, "type_masks": {k: _MASKS[v] for k, v in TYPES_MAP.items()},
    "types_map": TYPES_MAP, "reverse_types": REVERSE_TYPES_MAP,
    "s_dict_cls": "dict_cls", "s_custom": "custom_functions", "s_dict_cls_": "_dict_cls", "s_functions": "_functions",
    "s_table": "FUNCTION_TABLE", "s_validate": "_validate_arguments", "s_cmp_func": "COMPARATOR_FUNC",
    "s_eq_ops": "_EQUALITY_OPS", "s_is_true": "_is_true", "s_is_false": "_is_false", "s_map_type": "MAP_TYPE",
    "s_cache": "_CACHE", "s_max_size": "_MAX_SIZE", "s_name": "__name__", "s_prog": "_prog",
    "s_lines": "_lines", "s_count": "_count", "s_visit_": "_visit", "s_type_check": "_type_check",
    "s_type_check_single": "_type_check_single", "s_subtype_check": "_subtype_check",
    "s_allowed": "_get_allowed_pytypes", "s_convert": "_convert_to_jmespath_type",
    "s_colon": ":", "s_bs_tick": "\\`", "s_tick": "`", "s_bs_quote": "\\'", "s_quote": "'", "s_dquote": '"',
    "s_dash": "-", "s_dot_open": "digraph AST {", "s_dot_close": "}",
    "m_unknown_tok": "Unknown token %s", "m_unknown_tok_q": "Unknown token '%s'", "m_unknown_eq": "Unknown token '='",
    "m_unclosed": "Unclosed %s delimiter", "m_bad_token": "Bad token %s",
    "m_deprecated": "deprecated string literal syntax", "m_invalid": "invalid token", "m_syntax": "syntax error",
    "m_unexpected": "Unexpected token: %s", "m_expecting": "Expecting: %s, got: %s",
    "m_quoted_fn": "Quoted identifier not allowed for function names.", "m_bad_fn": "Invalid function name '%s'",
    "m_unknown_fn": "Unknown function: %s()", "m_recursion": "maximum recursion depth exceeded",
    "m_dict_changed": "dictionary changed size during iteration", "m_args": "wrong number of arguments",
    "m_dot_node": '%s [label="%s(%s)"]', "m_dot_edge": "  %s -> %s", "m_two": "%s%s",
    "l_dot": ["quoted_identifier", "unquoted_identifier", "lbracket", "lbrace"],
    "l_key": ["quoted_identifier", "unquoted_identifier"], "l_num_str": ["number", "string"],
    "l_str_num": ["string", "number"], "l_num": ["number"], "l_str": ["string"],
}

_fn_names = [f.split("=") for f in FUNCTIONS.split()]
_obj_names = OBJECTS.split()
_index = {n: i for i, n in enumerate([f[0] for f in _fn_names] + _obj_names)}
_table = (C.c_uint64 * len(_index))()
for _i, (_n, _sym) in enumerate(_fn_names):
    _table[_i] = C.cast(getattr(C.pythonapi, _sym), C.c_void_p).value
for _n in _obj_names:
    if _n == "tup_items":
        _table[_index[_n]] = tuple.__basicsize__
    elif _n != "pull_def" and not _n.startswith("c_"):
        _table[_index[_n]] = id(_objects.setdefault(_n, sys.intern(_n[2:])))
_api = bytes(_table)


def bind(name, obj):
    """Fill in a class that a later module defines (import time only)."""
    _objects[name] = obj
    _poke(name, id(obj))


def _poke(name, address):
    C.memmove(id(_api) + 32 + 8 * _index[name], C.byref(C.c_uint64(address)), 8)


class _MethodDef(C.Structure):
    _fields_ = [("name", C.c_char_p), ("meth", C.c_void_p), ("flags", C.c_int), ("doc", C.c_char_p)]


_path = os.environ.get("JMESPATH_BLOOD_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "libjp.dylib")
_lib = C.PyDLL(_path)
_new = C.PyDLL(None).PyCFunction_NewEx
_new.argtypes = [C.c_void_p, C.py_object, C.c_void_p]
_new.restype = C.py_object
_defs = []


def _define(name, flags):
    _defs.append(_MethodDef(name.encode(), C.cast(getattr(_lib, "jp_" + name), C.c_void_p).value, flags, None))
    return C.addressof(_defs[-1])


def _load(name):
    return _new(_define(name, 0x80), _api, None)  # METH_FASTCALL


for _n in ("search parse run tokenize ast visit step node builtin fcall validate type_check type_check_single "
           "allowed subtype key dot dot_visit equals is_false").split():
    globals()[_n] = _load(_n)
_poke("pull_def", _define("pull", 0x08))  # METH_O
