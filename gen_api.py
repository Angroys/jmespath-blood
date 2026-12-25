"""Development helper: prints the Blood `Api` struct from the one list of names in jmespath_blood/_native.py."""
import re, pathlib
src = (pathlib.Path(__file__).parent / "jmespath_blood/_native.py").read_text()
fns = re.search(r'FUNCTIONS = """(.*?)"""', src, re.S).group(1).split()
objs = re.search(r'OBJECTS = """(.*?)"""', src, re.S).group(1).split()
names = [f.split("=")[0] for f in fns] + objs
out = ["@repr(C)", "pub struct Api {", "    h0: u64, h1: u64, h2: u64, h3: u64,"]
for i in range(0, len(names), 6):
    out.append("    " + " ".join(f"{n}: u64," for n in names[i:i + 6]))
out.append("}")
text = "\n".join(out)
p = pathlib.Path(__file__).parent / "blood/jp.blood"
b = p.read_text()
p.write_text(re.sub(r"@repr\(C\)\npub struct Api \{.*?\n\}", lambda m: text, b, count=1, flags=re.S))
