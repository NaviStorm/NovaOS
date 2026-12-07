# Chargé par les lanceurs OD après définition de ROOT.
case "$(basename "$(dirname "$ROOT")")" in
 OS-worktrees) FAMILY=$(dirname "$(dirname "$ROOT")") ;;
 *) FAMILY=$(dirname "$ROOT") ;;
esac
export OD_BUILD="$FAMILY/OS-build/od"
export NOVAOS_TMPDIR="$OD_BUILD/tmp"
export TMPDIR="$NOVAOS_TMPDIR/"
export PYTHONDONTWRITEBYTECODE=1
python3 "$ROOT/livraison-od-0240/prepare-paths.py"
