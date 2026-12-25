#!/bin/sh
# Builds the shared library. BLOOD is the Blood compiler, 0.0.23.
cd "$(dirname "$0")/blood" || exit 1
BLOOD_DB="${BLOOD_DB:-$PWD/../db}" "${BLOOD:-blood}" build jp --emit cdylib -o ../jmespath_blood/libjp.dylib "$@"
