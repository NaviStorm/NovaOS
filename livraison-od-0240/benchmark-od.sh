#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/livraison-od-0240/paths.sh"
exec python3 "$ROOT/livraison-od-0240/benchmark.py" "$ROOT" "$@"
