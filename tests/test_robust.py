"""Leaks, threads, re-entry and deep recursion. A crash or an assertion is a failure."""
import gc, os, random, sys, threading, warnings
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(here), here]
import jmespath_blood as B
from jmespath_blood import functions, parser, visitor, lexer
import test_against_original as T
warnings.simplefilter("ignore")


def quiet(f):
    try: f()
    except Exception: pass


def everything():
    for e in T.EXPRS:
        for d in T.ODD: quiet(lambda: B.search(e, d))
        quiet(lambda: B.compile(e)._render_dot_file())
        quiet(lambda: visitor.TreeInterpreter().visit(B.compile(e).parsed, [{"a": 1}]))
    for e in T.BROKEN:
        quiet(lambda: B.search(e, {"a": 1}))
        quiet(lambda: list(lexer.Lexer().tokenize(e)))
    for n in T.FNS:
        for d in T.ODD: quiet(lambda: functions.Functions().call_function(n, [d]))
    parser.Parser.purge()


for _ in range(3): everything()
gc.collect(); before = sys.getallocatedblocks()
refs = [sys.getrefcount(x) for x in T.ODD]
for _ in range(10): everything()
gc.collect(); grown = sys.getallocatedblocks() - before
moved = [(repr(x)[:20], b, sys.getrefcount(x)) for x, b in zip(T.ODD, refs) if abs(sys.getrefcount(x) - b) > 5]
print("blocks grown in 10 rounds:", grown, "| reference counts moved:", moved)
assert grown < 200 and not moved


class Again(functions.Functions):
    @functions.signature({"types": []})
    def _func_again(self, x): return B.search("again(@)", x, OPTIONS)
    @functions.signature({"types": ["array"]})
    def _func_clear(self, x): x.clear(); return 1
OPTIONS = B.Options(custom_functions=Again())
try: B.search("again(@)", 1, OPTIONS)
except RecursionError: print("endless re-entry: RecursionError")
data = {"l": [[1], [2], [3]]}
data["l"][0] = data["l"]
print("list emptied while in use:", B.search("l[*].clear(@)", data, OPTIONS))

nested = 1
for _ in range(50000): nested = {"a": nested}
chain = ".".join(["a"] * 20000)
assert B.search(chain, nested) is not None
errors = []


def deep():
    for e in ("(" * 200000 + "a", "!" * 200000 + "a", "a" + "|a" * 50000, "[" * 200000, "a[?" * 100000, "{a:" * 100000, "a" + "[*]" * 100000,
              "map(&" * 50000, "a" + "[]" * 50000):
        try: B.search(e, {"a": [1]})
        except RecursionError: pass
        except B.parser.exceptions.JMESPathError: pass
        except Exception as x: errors.append(repr(x)[:200])
    for k in (1000, 2990, 2999, 3500):
        for make in (lambda: "(" * k + "a" + ")" * k, lambda: "[" * k + "a" + "]" * k, lambda: "a" + "|a" * k, lambda: "a" + "[]" * k,
                     lambda: "map(&" * (k // 3) + "a" + ",@)" * (k // 3)):
            try: B.search(make(), {"a": [1]})
            except (RecursionError, B.parser.exceptions.JMESPathError): pass
            try: repr(type(B.compile(make()).parsed))
            except RecursionError: pass


sys.setrecursionlimit(10**6)
deep()
t = threading.Thread(target=deep); t.start(); t.join()
sys.setrecursionlimit(1000)
assert not errors, errors
print("deep nesting with a recursion limit of 1,000,000: no crash, main thread and second thread")


def work(seed):
    rng = random.Random(seed)
    for _ in range(3000):
        k = rng.randint(1, 700)
        if B.search(f"[*].a{k % 7} | [{k}]", [{f"a{k % 7}": i} for i in range(k + 1)]) != k: errors.append(seed)
ts = [threading.Thread(target=work, args=(i,)) for i in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
assert not errors
print("8 threads: ok")
sys.setrecursionlimit(10**6)
threading.stack_size(256 * 1024)
t = threading.Thread(target=deep); t.start(); t.join()
assert not errors, errors
print("the same in a thread with a 256 KB stack: ok")
