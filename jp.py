#!/usr/bin/env python3
"""Command line: evaluate a JMESPath expression on JSON from a file or from standard input."""
import argparse
import json
import pprint
import sys

import jmespath_blood as jmespath
from jmespath_blood import exceptions as x

KINDS = [(x.ArityError, "invalid-arity"), (x.JMESPathTypeError, "invalid-type"),
         (x.UnknownFunctionError, "unknown-function"), (x.ParseError, "syntax-error")]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("expression")
    cli.add_argument("-f", "--filename", help="The filename containing the input data.  If a filename is not given "
                                              "then data is read from stdin.")
    cli.add_argument("--ast", action="store_true", help="Pretty print the AST, do not search the data.")
    args = cli.parse_args()
    if args.ast:
        print(pprint.pformat(jmespath.compile(args.expression).parsed))
        return 0
    if args.filename:
        with open(args.filename) as f:
            data = json.load(f)
    else:
        data = json.loads(sys.stdin.read())
    try:
        print(json.dumps(jmespath.search(args.expression, data), indent=4, ensure_ascii=False))
    except tuple(k for k, _ in KINDS) as e:
        print(f"{next(name for k, name in KINDS if isinstance(e, k))}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
