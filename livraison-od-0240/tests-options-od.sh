#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export TMPDIR=/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/tmp/
exec python3 "$ROOT/livraison-od-0240/differential.py" "$ROOT"
