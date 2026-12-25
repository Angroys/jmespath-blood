"""Compares this package with the installed original, result by result and error by error. Prints a count.

Usage: python tests/test_against_original.py COMPLIANCE_DIR [random cases]
"""
import collections, datetime, decimal, fractions, glob, json, math, os, pathlib, random, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jmespath as O
import jmespath_blood as B
from jmespath import parser as OP, visitor as OV, functions as OF, lexer as OL, ast as OA
from jmespath_blood import parser as BP, visitor as BV, functions as BF, lexer as BL, ast as BA

warnings.simplefilter("always")
count = collections.Counter()
bad = []


def norm(x, depth=0):
    """A value with its types, so that 1, 1.0 and True differ and NaN equals itself."""
    if depth > 60: return "deep"
    t = type(x)
    if t is dict or t is collections.OrderedDict: return (t.__name__, tuple((norm(k), norm(v, depth + 1)) for k, v in x.items()))
    if t in (list, tuple): return (t.__name__, tuple(norm(v, depth + 1) for v in x))
    if t.__name__ == "_Expression": return ("expression", norm(x.expression, depth + 1), t.__name__)
    if t.__module__.startswith("jmespath") : return t.__name__
    r = repr(x)
    return (t.__name__, r)


ATTRS = ("lex_position", "token_value", "token_type", "expression", "msg", "message", "lexer_position", "lexer_value",
         "expected_arity", "actual_arity", "function_name", "current_value", "actual_type", "expected_types", "args")


def scrub(s):
    import re
    return re.sub(r"0x[0-9a-f]+", "0x", s).replace("jmespath_blood", "jmespath")


def outcome(f):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            r = ("ok", norm(f()))
        except RecursionError:
            r = ("recursion",)
        except Exception as e:
            r = ("error", type(e).__name__, scrub(str(e)),
                 tuple((a, scrub(repr(norm(getattr(e, a))))) for a in ATTRS if hasattr(e, a)))
    return r + tuple((x.category.__name__, str(x.message)) for x in w)


def same(kind, info, fo, fb):
    o, b = outcome(fo), outcome(fb)
    count[kind] += 1
    if scrub(repr(o)) != scrub(repr(b)):
        count["FAILED " + kind] += 1
        bad.append((kind, info, o, b))


def case(kind, expr, data, options=None):
    kw = options or {}
    same(kind, (expr, data), lambda: O.search(expr, data, OV.Options(**kw) if options else None),
         lambda: B.search(expr, data, BV.Options(**kw) if options else None))


def parse_case(kind, expr):
    same(kind + " tokens", expr, lambda: list(OL.Lexer().tokenize(expr)), lambda: list(BL.Lexer().tokenize(expr)))
    same(kind + " tree", expr, lambda: O.compile(expr).parsed, lambda: B.compile(expr).parsed)


class Get:
    def get(self, k): return k * 2
class Raises:
    def get(self, k): raise AttributeError("x")
    def values(self): raise KeyError("boom")
class MyList(list): pass
class MyDict(dict): pass
class MyStr(str): pass
class MyInt(int): pass


ODD = [None, True, False, 0, 1, -1, 2, 0.0, 1.0, -0.0, 0.5, 1e300, math.inf, -math.inf, math.nan, 10**30, "", "a", "é", "日本",
       "\U0001f600", "\ud800", "0", "1", " 12 ", "1_0", "1e5", "abc", "nan", "9" * 5000, [], {}, [[]], [None], [0], [1, 2, 3],
       ["b", "a"], ["a", 1], [1, "a"], [1, True], [1.5, 2], [0.1] * 10, [math.nan, 1.0, 2.0], [[1, [2]], 3, [4]], {"a": 1},
       {"a": {"b": [1, 2]}}, [{"a": 1}, {"a": 2}, {"a": 1, "b": 2}], [{"a": "x"}, {"a": "b"}], [{"a": "x"}, {"a": 1}],
       [{"a": None}], [{"b": 1}], [{"a": [1]}, {"a": 2}], {"x": None, "y": 1}, {1: 2}, {(1, 2): 3}, {None: 1}, (), (1, 2), b"ab",
       {1, }, decimal.Decimal("1"), decimal.Decimal("2.5"), fractions.Fraction(1, 2), datetime.date(2020, 1, 2),
       collections.OrderedDict(a=1), MyList([1, 2]), MyDict(a=1), MyStr("a"), MyInt(1), Get(), Raises(), range(3), 1j,
       ["\u2028\x7f\n\t\"\\"], {"k\"": "\x00"}, [MyList([1]), 2], MyList([[1], 2])]

FNS = [b for b in OF.Functions.FUNCTION_TABLE]
EXPRS = ["@", "a", "a.b", "*", "*.*", "[]", "[][]", "[*]", "[*].a", "[0]", "[-1]", "[5]", "[::2]", "[::-1]", "[1:]", "[:1]", "[::0]",
         "[?@]", "[?a]", "[?a>`1`]", "[?a==`1`].b", "!@", "!a", "@ || `1`", "@ && `1`", "a || b", "[a, b]", "{x: a, y: b}", "[@, a][]",
         "@ == @", "a == `1`", "@ == `0`", "@ == `1`", "@ == `true`", "@ != `false`", "@ == ''", "@ < `1`", "@ >= `1`", "@ < 'b'",
         "a.b[0]", "a.b[*]", "[*][0]", "[0][0]", "[0][0:1]", "@[*].a | [0]", "&a", "[&a]", "type(&a)", "[].a", "`[1]`", "*[0]",
         "map(&a, @)", "map(&@, @)", "sort_by(@, &a)", "min_by(@, &a)", "max_by(@, &a)", "sort_by(@, &@)", "max_by(@, &@)",
         "sort_by(@, a)", "map(a, @)", "map(&a, &b)", "sort_by(&a, @)", "sort_by(@, `null` || &a)", "abs(&a)", "contains(@, `1`)",
         "contains(@, 'a')", "contains('abc', @)", "starts_with(@, 'a')", "ends_with(@, 'a')", "ends_with('ab', @)", "join(',', @)",
         "join(@, @)", "not_null(@, `1`)", "merge(@, `{\"z\": 1}`)", "merge(`{\"z\": 1}`, @)", "nope(@)", "abs(@, @)", "abs()",
         "not_null()", "merge()", "to_string([@, @])", "to_string({a: @})", "[?type(@) == 'number']", "length(@) > `1`"]
EXPRS += [f"{f}(@)" for f in FNS]

BROKEN = ["", " ", "\n", "\x00", "é", "a.é", "foo.", ".foo", "foo..bar", "foo[", "foo]", "foo[a", "[", "]", "[]]", "[?", "[?]", "[?a",
          "{", "{}", "{a}", "{a:", "{a:b", "{a:b,", "{a:b,}", "{a:b c:d}", "{'a':b}", "{\"a\":b}", "(", ")", "(a", "a)", "f(", "f(a",
          "f(a,", "f(a,)", "f(a b)", "f(,)", "\"f\"(a)", "@(a)", "(a)(b)", "a.b(c)", "a b", "a *", "a!", "a{b}", "=", "a=", "a = b", "a=b",
          "==", "a==", "!", "!!a", "-", "--1", "[-]", "[-1]", "[-01]", "[1 2]", "[1", "[1:", "[1:2:3:4]", "[1:2 3]", "[a:b]", "[:::]", "[:]",
          "[::]", "[1.2]", "`", "``", "` `", "`a", "`a`", "` a`", "`\"a`", "`\"a\"`", "`\\``", "`\\\\``", "`{`", "`[1,]`", "`01`", "`-0`",
          "`-`", "`1.0`", "`1e3`", "`NaN`", "`-Infinity`", "`nul`", "`\"\\u00e9\"`", "`\"\\ud800\"`", "`\x01`", "`\"\x01\"`", "'", "''",
          "'a", "'\\'", "'\\''", "'\\\\'", "'\\\\\\''", "'\n'", "'\ud800'", "\"", "\"\"", "\"a", "\"\\\"", "\"\\\"\"", "\"\\u2713\"",
          "\"\\ud83d\\ude00\"", "\"\\x\"", "\"\\u12\"", "\"a\nb\"", "\"\t\"", "\"é\"", "|", "||", "a|", "|a", "a||", "a|b|c", "a&&b||c&&d",
          "&", "&&", "a&b", "&&a", "<", "<=", "a<b", "a<b<c", "a<=b>=c", "a!=b", "*", "**", "*.*", "a.*", "a.*.b", "*a", "[*", "[*]", "[**]",
          "[*a]", "a[*]b", "a[*].*[0]", "a.[b]", "a.[b,c].d", "a.{b:c}.d", "a.'b'", "a.`1`", "a.1", "1", "12 ", "-1", "9" * 30, "[" + "9" * 30 + "]",
          "a[" + "-" + "9" * 5000 + "]", "9" * 5000, "a[][]", "a[].b[].c", "a[?b][?c]", "a[?b].c[]", "a[?b][]", "[][?a]", "a[0][1][2]", "a[0:1][0]",
          "a[0][0:1].b", "*[*]", "*[?a]", "*[]", "*.[a]", "a.b.c.d", "(a.b).c", "a.(b)", "(a|b).c", "!a.b", "!a==b", "&a.b|c", "a\u00a0b", "#", "$a",
          "a//b", "foo-bar", "_a1", "1a", "a\tb", "\ud800", "a[\"b\"]", "a['b']", "a[?b==`{\"c\": [1, 2]}`]", "[[a]]", "[{a:b}]", "a.b[*", "a.b[1:*]"]


def random_expr(rng):
    parts = ["a", "b", "c", "foo", ".", ".", "[", "]", "[0]", "[-1]", "[1:]", "[::-1]", "[*]", "[]", "[?", "*", "|", "||", "&&", "!", "&", "(", ")",
             "{", "}", ":", ",", "@", "==", "!=", "<", ">=", "=", "`1`", "`\"x\"`", "`[1,2]`", "`x`", "'r'", "\"q\"", "\"q\\n\"", "1", "-", " ", "length(",
             "sort(", "map(&", "sort_by(", "to_string(", "é", "\\", "`", "'", "\""]
    return "".join(rng.choice(parts) for _ in range(rng.randint(1, 9)))


def good_expr(rng, d=0):
    r = lambda: good_expr(rng, d + 1)
    if d > 4: return rng.choice(["a", "b", "c", "@", "`1`", "'x'", "`0`", "*"])
    f1 = lambda: rng.choice(FNS) + "(" + r() + ")"
    return rng.choice([
        lambda: rng.choice("abc"), lambda: "@", lambda: rng.choice(["`1`", "`2.5`", "`null`", "`[]`", "`true`", "'x'"]),
        lambda: f"{r()}.{rng.choice(['a', 'b', 'c', '*'])}", lambda: f"{r()}[{rng.randint(-3, 3)}]", lambda: f"{r()}[*]", lambda: f"{r()}[]",
        lambda: f"{r()}[?{r()}]", lambda: f"{r()} {rng.choice(['==', '!=', '<', '<=', '>', '>='])} {r()}", lambda: f"{r()} || {r()}",
        lambda: f"{r()} && {r()}", lambda: f"!{r()}", lambda: f"({r()})", lambda: f"{r()} | {r()}", lambda: f"[{r()}, {r()}]",
        lambda: f"{{a: {r()}, b: {r()}}}", lambda: f"{r()}[{rng.randint(-3, 3)}:{rng.randint(-3, 3)}:{rng.choice([-2, -1, 1, 2])}]", f1, f1,
        lambda: f"{rng.choice(['sort_by', 'min_by', 'max_by'])}({r()}, &{r()})", lambda: f"map(&{r()}, {r()})", lambda: f"contains({r()}, {r()})",
        lambda: f"join('-', {r()})", lambda: f"merge({r()}, {r()})", lambda: f"not_null({r()}, {r()})"])()


def random_data(rng, d=0):
    k = rng.randint(0, 8 if d < 4 else 5)
    if k == 0: return None
    if k == 1: return rng.choice([True, False])
    if k == 2: return rng.randint(-3, 5)
    if k == 3: return rng.choice([0.0, 1.0, 2.5, -1.5, 1e20])
    if k in (4, 5): return rng.choice(["", "a", "b", "x", "é", "12", "3.5"])
    if k == 6: return [random_data(rng, d + 1) for _ in range(rng.randint(0, 4))]
    if k == 7: return [{"a": rng.randint(0, 5), "b": random_data(rng, d + 1)} for _ in range(rng.randint(0, 4))]
    return {c: random_data(rng, d + 1) for c in "abc" if rng.random() < .8}


def main(folder, rounds):
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        for group in json.loads(pathlib.Path(path).read_text("utf-8")):
            for c in group["cases"]:
                parse_case("compliance", c["expression"])
                case("compliance search", c["expression"], group["given"])
    for e in BROKEN:
        parse_case("odd expression", e)
        case("odd expression search", e, {"a": [{"b": 1, "c": [1]}], "b": 2, "": 3})
    for e in EXPRS:
        for d in ODD: case("odd data", e, d)
        for d in ODD[::3]: case("odd data, OrderedDict", e, d, {"dict_cls": collections.OrderedDict})
    for d in ODD:
        for x in ODD:
            same("comparison", (d, x), lambda: [O.search(f"a {op} b", {"a": d, "b": x}) for op in ("==", "!=")],
                 lambda: [B.search(f"a {op} b", {"a": d, "b": x}) for op in ("==", "!=")])
            case("ordering", "a < b", {"a": d, "b": x})
    for e in [None, 0, 5, 1.5, b"a", b"", (), ("a",), ("a", ".", "b"), ("a", 1), ["a"], {"a"}, frozenset("a"), MyStr("a.b"), {}, object, True]:
        case("not text", e, {"a": {"b": 1}})
    rng = random.Random(5)
    for _ in range(rounds):
        e = random_expr(rng)
        parse_case("random tokens", e)
        case("random tokens search", e, random_data(rng))
    for _ in range(rounds):
        case("random expression", good_expr(rng), {c: random_data(rng) for c in "abc"})
        if _ % 500 == 0: OP.Parser.purge(); BP.Parser.purge()
    # The interpreter given a tree, its own subclass, custom functions.
    def custom(m, F):
        class C(F.Functions):
            @F.signature({"types": ["array-number", "array-string"]}, {"types": ["expref"]})
            def _func_two(self, x, e): return [len(x), [e.visit(e.expression, i) for i in x], self._func_sort_by(x, e)]
            @F.signature({"types": ["string", "null"]}, {"types": [], "variadic": True})
            def _func_var(self, *a): return list(a)
        return C()
    class OT(OV.TreeInterpreter):
        def visit_field(self, node, value): return ["F", super().visit_field(node, value)]
    class BT(BV.TreeInterpreter):
        def visit_field(self, node, value): return ["F", super().visit_field(node, value)]
    for e in EXPRS + ["two(@, &@)", "two(@, @)", "var(@, @)", "var('a')", "var()", "var(@)"]:
        for d in ODD:
            same("custom functions", (e, d), lambda: O.search(e, d, OV.Options(custom_functions=custom(O, OF))),
                 lambda: B.search(e, d, BV.Options(custom_functions=custom(B, BF))))
            same("tree", (e, d), lambda: OV.TreeInterpreter().visit(O.compile(e).parsed, d), lambda: BV.TreeInterpreter().visit(B.compile(e).parsed, d))
            same("subclass", (e, d), lambda: OT().visit(O.compile(e).parsed, d), lambda: BT().visit(B.compile(e).parsed, d))
        same("dot", e, lambda: O.compile(e)._render_dot_file(), lambda: B.compile(e)._render_dot_file())
    for name in FNS:
        for d in ODD:
            for args in ([d], [d, d], []):
                same("call_function", (name, args), lambda: OF.Functions().call_function(name, args), lambda: BF.Functions().call_function(name, args))
    nodes = [{}, {"type": "x"}, {"type": "field"}, {"type": "field", "value": "a"}, {"type": "field", "value": "a", "children": []}, {"type": "pipe", "children": []},
             {"type": "or_expression", "children": []}, {"type": "comparator", "value": "zz", "children": [OA.current_node()] * 2}, {"type": "literal", "value": []},
             {"type": "index", "value": "a", "children": []}, {"type": "slice", "children": [None, 1, None]}, {"type": "slice", "children": ["a", 1, None]},
             {"type": "pipe", "children": [{"type": "current", "children": []}, {"type": "nope"}]}, {"type": "multi_select_dict", "children": [{"type": "x"}]},
             {"type": "function_expression", "value": "length", "children": [OA.current_node()]}, {"type": 5}, None, 5, [], "a"]
    for n in nodes:
        for d in ({"a": 1}, [1, 2], None):
            same("hand-made tree", (n, d), lambda: OV.TreeInterpreter().visit(n, d), lambda: BV.TreeInterpreter().visit(n, d))
    names = [("current_node", ()), ("identity", ()), ("literal", (1,)), ("literal", (None,)), ("index", (1,)), ("field", ("a",)), ("slice", (1, None, 2)), ("comparator", ("eq", 1, 2)),
             ("function_expression", ("f", [1])), ("key_val_pair", ("k", 1)), ("filter_projection", (1, 2, 3)), ("pipe", (1, 2)), ("subexpression", ([1],)), ("expref", (1,))]
    for n, a in names: same("ast", n, lambda: getattr(OA, n)(*a), lambda: getattr(BA, n)(*a))
    # Hostile sizes. Both may give a result or RecursionError.
    for n in (10, 100, 5000, 100000):
        for e in ("(" * n + "a" + ")" * n, "[" * n, "!" * n + "a", "a" + ".a" * n, "a" + "|a" * n, "a" + "[0]" * n, "a" + "[*]" * n, "&" * n,
                  "[?" * n, "{a:" * n, "f(" * n, "a" * n, "'" + "x" * n + "'", "`" + "[" * n, "a" + "||a" * n, "a" + "[]" * n, "\"" + "é" * n + "\"", " " * n):
            same("hostile", e[:20] + str(n), lambda: O.search(e, {"a": 1}), lambda: B.search(e, {"a": 1}))
    deep = []
    for _ in range(100000): deep = [deep]
    for e in ("to_string(@)", "[]", "@ == @", "length(@)", "[0][0]", "contains(@, @)"):
        same("deep data", e, lambda: len(str(type(O.search(e, deep)))), lambda: len(str(type(B.search(e, deep)))))
    loop = {"a": 1}; loop["self"] = loop
    for e in ("to_string(@)", "self.self.self.a", "keys(@)"): case("cyclic data", e, loop) if e != "to_string(@)" else same(
        "cyclic data", e, lambda: O.search(e, loop), lambda: B.search(e, loop))
    failed = sum(v for k, v in count.items() if k.startswith("FAILED"))
    for k, v in sorted(count.items()): print(f"{v:7} {k}")
    for kind, info, o, b in bad[:int(os.environ.get("SHOW", 15))]:
        print("\n", kind, repr(info)[:200], "\n   original:", repr(o)[:400], "\n   blood:   ", repr(b)[:400])
    total = sum(v for k, v in count.items() if not k.startswith("FAILED"))
    print(f"{total - failed} of {total} the same")
    return failed != 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20000))
