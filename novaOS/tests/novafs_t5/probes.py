# SPDX-License-Identifier: MIT
"""Instrument only the private metered source export; never a shipped syscall."""
from pathlib import Path
import os
import sys
root=Path(sys.argv[1]).resolve(strict=True)
if root.parent!=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True):raise ValueError("source export")
def change(name,old,new):
    p=root/name
    text=p.read_text()
    if text.count(old)!=1:raise ValueError((name,old))
    p.write_text(text.replace(old,new))
p="components/vi/main.rs"
change(p,"        let mut sizes =",'''        let mark = |s: &[u8]| { rt::call(rt::DEBUG_WRITE,s.as_ptr() as u64,s.len() as u64,0); };
        mark(b"SAVE start");
        let mut sizes =''')
change(p,"        self.ask(wire::SAVE, &[])?;",'        self.ask(wire::SAVE, &[])?;\n        mark(b"SAVE end");')
p="novaOS/tests/compteur_sauvegarde.rs"
change(p,"static ACTIVE:",'''static STREAM: [AtomicU64;4] = [const {AtomicU64::new(0)};4];
static MAILBOX_RETRIES: [AtomicU64;2] = [const {AtomicU64::new(0)};2];
pub fn retry(put:bool) { if ACTIVE.load(Relaxed) { MAILBOX_RETRIES[usize::from(!put)].fetch_add(1,Relaxed); }}
pub fn stream_reply(from:u64, to:u64, frame:&[u8]) {
    if from != ROLES[2].load(Relaxed) || to != ROLES[0].load(Relaxed) || frame.len()!=128 || frame[0]!=1 || frame[2]!=4 {return;}
    let op=frame[1]; let n=u32::from_le_bytes(frame[4..8].try_into().unwrap());
    if ACTIVE.load(Relaxed) && matches!(op,2|3) {
        let i=2*usize::from(op==3);
        STREAM[i].fetch_add(1,Relaxed);
        STREAM[i+1].fetch_add(n.into(),Relaxed);
    }
}
static ACTIVE:''')
change(p,".chain(&ASYNC)",".chain(&STREAM).chain(&MAILBOX_RETRIES).chain(&ASYNC)")
change(p,"    ACTIVE.store(false, Relaxed);",'''    ACTIVE.store(false, Relaxed);
    hal::log(format_args!("SAVE stream={:?} retries={:?}",STREAM.each_ref().map(|c|c.load(Relaxed)),MAILBOX_RETRIES.each_ref().map(|c|c.load(Relaxed))));''')
p="novaOS/kernel/src/sched/process/ipc/bulk.rs"
for err,put in [("WOULD_BLOCK","true"),("REFUSED","false")]:
    change(p,"return Ok(Err("+err+"));","crate::mesures_save::retry("+put+"); return Ok(Err("+err+"));")
# Observe successful driver replies in the same receive operation as IPC accounting.
# The independent hardware counter still counts every actual page and barrier.
p = "novaOS/kernel/src/sched/process/ipc/traffic.rs"
old = "crate::mesures_save::delivery(self.waits.get(i).pid.number, pid.number, kind);"
change(p, old, old + """
                    if kind == 1 {
                        crate::mesures_save::stream_reply(self.waits.get(i).pid.number,
                            pid.number, &msg.bytes[..msg.len as usize]);
                    }""")
