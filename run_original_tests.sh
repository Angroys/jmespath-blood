#!/bin/sh
# Runs the original's test suite (tests/ and extra/ of its source release, given as $1) against this package.
# JMESPATH_IMPL=original runs it against the installed original instead.
here=$(cd "$(dirname "$0")" && pwd)
cd "$1" && PYTHONPATH="$here/tests" exec "${PYTHON:-python3}" -m pytest -q -p no:cacheprovider -c /dev/null --rootdir . -p conftest_blood tests extra
