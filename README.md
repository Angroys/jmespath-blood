# jmespath-blood: a jmespath.py alternative in Blood for querying JSON in Python

jmespath-blood is an independent rewrite of [jmespath](https://github.com/jmespath/jmespath.py) 1.1.0 for Python, with the lexer, parser, and evaluator written in [Blood](https://github.com/anomalyco/blood). It lets Python code query JSON-like structures through `import jmespath` or `jmespath_blood` with the original's modules, names, results, and errors. It is not affiliated with the original project and only supports macOS 15 or later on Apple silicon with 64-bit CPython 3.11 or later with the GIL.

```python
import jmespath_blood as jmespath
jmespath.search("people[?age > `30`].name", data)
```

Part of [Mac on Blood](https://github.com/Angroys/mac-on-blood), a collection of open source tools and Python libraries rebuilt in Blood.

## Install

Needs a Mac with Apple silicon, macOS 15 or later. No compiler, no Blood and no setup. Download the `.whl` file from the
[latest release](../../releases/latest), then:

```sh
pip install jmespath_blood-1.1.0-py3-none-macosx_15_0_arm64.whl
```

Your code stays the same: `import jmespath` now uses this version, whether or not the original is installed.

- `BLOOD_OFF=jmespath` in the environment uses the original for one run, if it is installed.
- `pip uninstall jmespath-blood` brings the original back.

The original's own tests, run on the installed package with `import jmespath` unchanged: all pass, 1 is skipped, as with the original.
In one mixed task with equal results it took 0.154 ms, the original 2.83 ms, with a peak memory of 26 MB against 25 MB
(fastest runs, Python 3.13, M4 Mac). More cases, also slower ones, are under the measurements below.

## Build

`BLOOD=/path/to/blood ./build.sh` (Blood 0.0.23) writes `jmespath_blood/libjp.dylib`. Needs macOS on Apple silicon and
64-bit CPython 3.11 or later with the GIL; tested with 3.11, 3.12, 3.13 and 3.15.

## How it works

`blood/` holds the code. It reads and makes Python objects directly through the interpreter's C API, whose addresses
Python hands over with ctypes. Python's own sort, `sum`, number parsing and, for unusual JSON, its `json` module are
called, as the original does. The files in `jmespath_blood/` define the classes and pass the work on.

## Tests

- The original's test suite: `./run_original_tests.sh SOURCE_OF_JMESPATH` gives 998 passed, 1 skipped, the same as the
  original itself.
- `tests/test_against_original.py COMPLIANCE_DIR` compares results, types, errors and warnings with the installed
  original: 139,578 of 139,578 the same.
- `tests/test_robust.py`: leaks, threads, re-entry and deep nesting.

## Not the same as the original

- CPython 3.9 and 3.10, PyPy, free-threaded Python, Linux and Windows: `ImportError`.
- The internal methods of `Parser` (`_token_nud_*`, `_parse_*`, ...) and `Lexer` (`_consume_*`, ...) do not exist, nor do
  `visitor._equals` and its helpers. A subclass that overrides them gets `NotImplementedError`.
- Changes made to `TreeInterpreter.COMPARATOR_FUNC` or to `Functions` itself at run time (rather than in a subclass)
  are not seen by `search`.
- The recursion limit counts from the call, not from the bottom of the stack, and at most about 3,000 levels are
  allowed however high the limit is set.

## Measurements

`python bench.py`, Apple silicon, CPython 3.12, medians of 9 runs on a busy machine, in milliseconds:

| Case | Original | Blood |
|---|---|---|
| `search foo.bar.baz[1], cached expression` | 0.0028 | 0.0002 |
| `search EC2-style filter, small data, cached` | 0.0201 | 0.0008 |
| `compile foo.bar.baz[1], not cached` | 0.0069 | 0.0005 |
| `compile EC2-style filter, not cached` | 0.0264 | 0.0012 |
| `compile and search EC2-style filter, not cached` | 0.0480 | 0.0019 |
| `tokenize EC2-style filter (list of dicts)` | 0.0132 | 0.0030 |
| `custom function double(foo.bar.baz[1]), small` | 0.0042 | 0.0007 |
| `TreeInterpreter subclass, small` | 0.0257 | 0.0255 |
| `people[*].name, 20000 records` | 3.7802 | 0.6843 |
| `filter and reshape, 20000 records` | 42.1145 | 2.4888 |
| `people[].tags[], 20000 records` | 15.4340 | 1.7415 |
| `sort_by(people, &name)[*].id, 20000 records` | 19.8982 | 5.8275 |
| `max_by(people, &score), 20000 records` | 6.7886 | 0.4225 |
| `sum(people[*].age), 20000 records` | 5.1350 | 0.5570 |
| `to_string(people), 20000 records` | 18.0350 | 11.4685 |

Peak memory of a process that runs the 20,000-record cases: 45.4 MB with the original, 46.0 MB with Blood (medians of 7;
`mem.py`).

## Questions

### Can jmespath-blood replace jmespath.py in Python applications?

On macOS 15 or later with Apple silicon and 64-bit CPython 3.11 or later with the GIL, it passes the original suite with 998 passed and 1 skipped and matches 139,578 of 139,578 compliance checks. It cannot replace jmespath.py on Linux, Windows, CPython 3.9 or 3.10, PyPy, or free-threaded Python, where importing it raises `ImportError`. Code that overrides internal `Parser`, `Lexer`, or `visitor._equals` methods, mutates `TreeInterpreter.COMPARATOR_FUNC` or `Functions` at run time, or needs more than about 3,000 recursion levels is also unsupported.

### How does jmespath-blood compare in speed and memory to jmespath.py?

In benchmarks measured by this project on Apple silicon with CPython 3.12, filtering and reshaping 20,000 records took 2.4888 ms versus 42.1145 ms for the original, and `people[*].name` on 20,000 records took 0.6843 ms versus 3.7802 ms. A small `TreeInterpreter` subclass ran at nearly the same speed, 0.0255 ms versus 0.0257 ms. Peak memory on the 20,000-record cases measured by this project was 46.0 MB compared to 45.4 MB for the original.

### How does jmespath-blood interact with Python objects compared to jmespath.py?

The Blood code reads and creates Python objects directly through CPython's C API using addresses passed over ctypes, while calling Python's own `sort`, `sum`, number parsing, and `json` module for unusual JSON as the original does. You can bypass it for a single run with `BLOOD_OFF=jmespath` or restore the original package with `pip uninstall jmespath-blood`.

## Licence

MIT, like the original: Copyright (c) 2013 Amazon.com, Inc. or its affiliates. JMESPath and jmespath.py are by James
Saryerwinnie and contributors. See `LICENSE`.
