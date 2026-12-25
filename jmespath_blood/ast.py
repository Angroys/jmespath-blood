"""Makers of syntax tree nodes: dicts with a type, children and, for some, a value."""
from ._native import KINDS as _KINDS, node as _node

_id = {k: i for i, k in enumerate(_KINDS)}.__getitem__


def comparator(name, first, second):
    return _node(_id("comparator"), [first, second], name)


def current_node():
    return _node(_id("current"), [])


def expref(expression):
    return _node(_id("expref"), [expression])


def function_expression(name, args):
    return _node(_id("function_expression"), args, name)


def field(name):
    return _node(_id("field"), [], name)


def filter_projection(left, right, comparator):
    return _node(_id("filter_projection"), [left, right, comparator])


def flatten(node):
    return _node(_id("flatten"), [node])


def identity():
    return _node(_id("identity"), [])


def index(index):
    return _node(_id("index"), [], index)


def index_expression(children):
    return _node(_id("index_expression"), children)


def key_val_pair(key_name, node):
    return _node(_id("key_val_pair"), [node], key_name)


def literal(literal_value):
    return _node(_id("literal"), [], literal_value)


def multi_select_dict(nodes):
    return _node(_id("multi_select_dict"), nodes)


def multi_select_list(nodes):
    return _node(_id("multi_select_list"), nodes)


def or_expression(left, right):
    return _node(_id("or_expression"), [left, right])


def and_expression(left, right):
    return _node(_id("and_expression"), [left, right])


def not_expression(expr):
    return _node(_id("not_expression"), [expr])


def pipe(left, right):
    return _node(_id("pipe"), [left, right])


def projection(left, right):
    return _node(_id("projection"), [left, right])


def subexpression(children):
    return _node(_id("subexpression"), children)


def slice(start, end, step):
    return _node(_id("slice"), [start, end, step])


def value_projection(left, right):
    return _node(_id("value_projection"), [left, right])
