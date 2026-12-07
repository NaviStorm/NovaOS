#!/bin/sh
# Only the private reference export receives the historical save probe.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
cd "$root"
base=bcc84c7ea1916a2e56d7a6428666500e7f458b2b
: "${NOVAOS_TMPDIR:?}"
case "$(cd "$NOVAOS_TMPDIR" && pwd -P)" in "$(cd .. && pwd -P)"/tmp/*) ;; *) exit 2;; esac
df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 31*1024*1024)}'
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export RUSTC="$(rustup which --toolchain stable rustc)" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/meters-target"
src=$(mktemp -d "$NOVAOS_TMPDIR/meters.XXXXXX")
git archive "$base" components novaFS novaOS | tar -x -C "$src"
(cd "$src" && patchfile=novaOS/tests/fixtures/io-0166-sauvegarde.patch &&
 git apply --no-index --exclude=novaOS/kernel/src/main.rs --exclude=novaOS/kernel/src/sched/process/ipc/bulk.rs "$patchfile")
python3 -B - "$src" <<'PY'
from pathlib import Path
import sys
root=Path(sys.argv[1])
def once(path,old,new):
    p=root/path
    s=p.read_text()
    if s.count(old)!=1: raise ValueError(path)
    p.write_text(s.replace(old,new))
once("novaOS/kernel/src/main.rs","mod memory;",'#[path = "../../tests/compteur_sauvegarde.rs"]\nmod mesures_save;\nmod memory;')
once("novaOS/kernel/src/sched/process/ipc/bulk.rs","            Ok(Ok(len))","            crate::mesures_save::lot(put);\n            Ok(Ok(len))")
counter="novaOS/tests/compteur_sauvegarde.rs"
once(counter,"static EDITOR:", """static ROLES: [AtomicU64;4] = [const {AtomicU64::new(0)};4];
pub fn roles(ids:[u64;4]) {
    for (slot,id) in ROLES.iter().zip(ids) {slot.store(id,Relaxed);}
}
static EDITOR:""")
once(counter,"1..=4 => Some(p as usize - 1),","p if ROLES.iter().any(|v|v.load(Relaxed)==p) => ROLES.iter().position(|v|v.load(Relaxed)==p),")
once(counter,'if pid > 4 && s == b"SAVE start"', 'if !ROLES.iter().any(|v|v.load(Relaxed)==pid) && s == b"SAVE start"')
once(counter,"[1, 2, 3, 4, pid]", "[ROLES[0].load(Relaxed),ROLES[1].load(Relaxed),ROLES[2].load(Relaxed),ROLES[3].load(Relaxed),pid]")
once(counter,"static UNKNOWN:", """static ASYNC: [AtomicU64;3]=[const {AtomicU64::new(0)};3];
pub fn async_event(i:usize) { if ACTIVE.load(Relaxed) {ASYNC[i].fetch_add(1,Relaxed);} }
static UNKNOWN:""")
once(counter,".chain(&BULK)",".chain(&ASYNC).chain(&BULK)")
once(counter,"    ACTIVE.store(false, Relaxed);","    ACTIVE.store(false, Relaxed);\n    hal::log(format_args!(\"SAVE asynchrones={:?}\",ASYNC.each_ref().map(|v|v.load(Relaxed))));")
once("novaOS/kernel/src/sched/process/ipc/traffic.rs","crate::mesures_save::unexpected();","crate::mesures_save::async_event(match head {Head::Deposit=>0,Head::EndOfStream=>1,Head::Notification=>2,Head::Offer(_)=>unreachable!()});")
p=root/counter
code=p.read_text().replace("pid == 2", "pid == ROLES[1].load(Relaxed)").replace("pid == 3","pid == ROLES[2].load(Relaxed)")
p.write_text(code)
once("novaOS/kernel/src/sched/process/storage.rs",'    hal::log(format_args!(\n        "BLOC chaine',
     '    crate::mesures_save::roles([relay.0.number,service.0.number,driver.0.number,app.0.number]);\n    hal::log(format_args!(\n        "BLOC chaine')
PY
for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do
 (cd "$src/novaOS" && rustup run stable cargo build --offline --locked --release --target "$target")
done
python3 -B novaOS/tests/nsh_6f/reference.py --instrumented
