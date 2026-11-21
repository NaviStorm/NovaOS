#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export NOVAOS_TMPDIR=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp
export TMPDIR="$NOVAOS_TMPDIR/"
exec python3 "$ROOT/livraison-od-0240/exclusive.py" "tests différentiels macOS" python3 "$ROOT/livraison-od-0240/tests-all.py" "$ROOT"
