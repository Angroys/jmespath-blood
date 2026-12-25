"""Times this package against the original in one Python process; medians of 9 runs, results compared first."""
import gc, json, os, pathlib, statistics, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jmespath as O
import jmespath_blood as B

N = int(os.environ.get("N", 20000))
big = {"people": [{"id": i, "name": f"name {i * 7919 % N}", "age": i * 31 % 90, "score": i * 0.37 % 10, "tags": ["a", "b", f"t{i % 50}"],
                   "address": {"city": f"city {i % 100}", "zip": i} if i % 10 else None, "state": "running" if i % 3 else "stopped"}
                  for i in range(N)]}
small = {"foo": {"bar": {"baz": [0, 1, 2, 3]}}, "Reservations": [{"Instances": [
    {"InstanceId": f"i-{i}", "State": {"Name": "running" if i % 2 else "stopped"}, "Tags": [{"Key": "Name", "Value": f"n{i}"}]} for i in range(5)]}]}
EC2 = "Reservations[].Instances[?State.Name=='running'].{id: InstanceId, name: Tags[?Key=='Name'] | [0].Value}[]"


class Opt:
    pass


def options(m):
    class F(m.visitor.functions.Functions):
        @m.visitor.functions.signature({"types": ["number"]})
        def _func_double(self, x): return x * 2
    return m.Options(custom_functions=F())


def uncached(m, e):
    p = m.parser.Parser
    def run():
        p._CACHE.clear()
        return m.compile(e)
    return run


def cold(m, e, d):
    p = m.parser.Parser
    def run():
        p._CACHE.clear()
        return m.search(e, d)
    return run


def subclass(m):
    class T(m.visitor.TreeInterpreter):
        def visit_field(self, node, value): return super().visit_field(node, value)
    tree = m.compile(EC2).parsed
    return lambda: T().visit(tree, small)


CASES = [
    ("search foo.bar.baz[1], cached expression", 2000, lambda m: lambda: m.search("foo.bar.baz[1]", small)),
    ("search EC2-style filter, small data, cached", 500, lambda m: lambda: m.search(EC2, small)),
    ("compile foo.bar.baz[1], not cached", 500, lambda m: uncached(m, "foo.bar.baz[1]")),
    ("compile EC2-style filter, not cached", 100, lambda m: uncached(m, EC2)),
    ("compile and search EC2-style filter, not cached", 100, lambda m: cold(m, EC2, small)),
    ("tokenize EC2-style filter (list of dicts)", 100, lambda m: lambda: list(m.parser.lexer.Lexer().tokenize(EC2))),
    ("custom function double(foo.bar.baz[1]), small", 500, lambda m: (lambda o: lambda: m.search("double(foo.bar.baz[1])", small, o))(options(m))),
    ("TreeInterpreter subclass, small", 50, subclass),
    (f"people[*].name, {N} records", 1, lambda m: lambda: m.search("people[*].name", big)),
    (f"filter and reshape, {N} records", 1, lambda m: lambda: m.search("people[?age > `40` && state == 'running'].{n: name, c: address.city}", big)),
    (f"people[].tags[], {N} records", 1, lambda m: lambda: m.search("people[].tags[]", big)),
    (f"sort_by(people, &name)[*].id, {N} records", 1, lambda m: lambda: m.search("sort_by(people, &name)[*].id", big)),
    (f"max_by(people, &score), {N} records", 1, lambda m: lambda: m.search("max_by(people, &score).id", big)),
    (f"sum(people[*].age), {N} records", 1, lambda m: lambda: m.search("sum(people[*].age)", big)),
    (f"to_string(people), {N} records", 1, lambda m: lambda: m.search("to_string(people)", big)),
]


def plain(x): return x.parsed if hasattr(x, "parsed") else x


if __name__ == "__main__":
    out = []
    for name, loops, make in CASES:
        fo, fb = make(O), make(B)
        assert plain(fo()) == plain(fb()), name
        times = ([], [])
        for _ in range(9):
            for f, t in ((fo, times[0]), (fb, times[1])):
                r = f(); gc.collect()
                s = time.perf_counter()
                for _ in range(loops): r = f()
                t.append((time.perf_counter() - s) / loops * 1000)
                del r
        o, b = map(statistics.median, times)
        out.append({"case": name, "original_ms": round(o, 6), "blood_ms": round(b, 6)})
        print(f"{name:58} {o:11.5f} ms {b:11.5f} ms {o / b:6.1f}x")
    pathlib.Path(os.path.dirname(os.path.abspath(__file__)), "bench.json").write_text(json.dumps(out, indent=1))
