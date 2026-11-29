"""Host-side resource guard for authorized 6F functional cases under the shared lock."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shlex
import signal
import shutil
import subprocess
import threading

def require(value,message):
    if not value:raise RuntimeError(message)

def sample(approved,work):
    rows={}
    for line in subprocess.check_output(["ps","-axo","pid=,ppid=,pcpu=,rss=,command="],text=True).splitlines():
        fields=line.strip().split(None,4)
        if len(fields)==5:rows[int(fields[0])]=(int(fields[1]),float(fields[2]),int(fields[3]),fields[4])
    def ours(pid):
        seen=set()
        while pid in rows and pid not in seen:
            if pid==os.getpid():return True
            seen.add(pid);pid=rows[pid][0]
        return False
    external=[]; guests=[]
    for pid,(_,cpu,rss,cmd) in rows.items():
        exe=Path(cmd.split(None,1)[0]).name
        require(exe!="hyperfine","benchmark running")
        if not exe.startswith("qemu-system-"):continue
        if ours(pid):
            guests.append((cpu,rss));continue
        require(approved is not None,"external emulator during exclusive cell")
        args=shlex.split(cmd)
        require(exe=="qemu-system-aarch64" and "virt,accel=hvf" in args and
                not any(a in args for a in ("-blockdev","-hda","-hdb","-hdc","-hdd","-cdrom","-sd","-pflash","-fsdev","-virtfs","-iscsi","-readconfig","-incoming","-snapshot","-object","-add-fd")),
                "unattributed emulator")
        drives=[args[i+1] for i,a in enumerate(args) if a=="-drive"]
        require(drives,"unattributed drives")
        for drive in drives:
            names=[token[5:] for token in drive.split(",") if token.startswith("file=")]
            require(len(names)==1,"ambiguous image")
            path=Path(names[0]).resolve(strict=True)
            require(path.is_relative_to(approved) and path.is_file() and not path.is_relative_to(work),
                    "media outside the authorized independent project")
        external.append((cpu,rss))
    disk=shutil.disk_usage(work).free
    require(disk>=30*(1<<30),"disk reserve")
    return dict(external_vms=len(external),external_cpu_percent=sum(v[0] for v in external),
                external_rss_kib=sum(v[1] for v in external),guest_cpu_percent=sum(v[0] for v in guests),
                guest_rss_kib=sum(v[1] for v in guests),disk_free_bytes=disk,load_1min=os.getloadavg()[0])

@contextmanager
def observe(trees,case,exclusive=False):
    work=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    external=os.environ.get("NOVA6F_EXTERNAL_VM_ROOT")
    approved=Path(external).resolve(strict=True) if external and not exclusive else None
    require(work.parent==(trees/"tmp").resolve(),"private campaign")
    if approved is not None:
        require(approved.is_dir() and not trees.is_relative_to(approved) and
                not approved.is_relative_to(trees),"independent workspaces")
    readings=[sample(approved,work)]
    errors=[]
    stop=threading.Event()
    def watch():
        while not stop.wait(0.5 if exclusive else 2):
            try:readings.append(sample(approved,work))
            except Exception as exc:
                errors.append(type(exc).__name__)
                os.kill(os.getpid(),signal.SIGINT)
                return
    worker=threading.Thread(target=watch,daemon=True)
    worker.start()
    try:yield
    finally:
        stop.set();worker.join()
        readings.append(sample(approved,work))
        row=dict(case=case,mode="exclusive" if exclusive else ("functional-coexistence" if approved else "functional-exclusive"),official_timing=exclusive,samples=len(readings),errors=errors,
                 peak={k:max(r[k] for r in readings) for k in readings[0] if k!="disk_free_bytes"},
                 min_disk_free_bytes=min(r["disk_free_bytes"] for r in readings),
                 host_ram_bytes=int(subprocess.check_output(["sysctl","-n","hw.memsize"])))
        with (work/("exclusive.jsonl" if exclusive else "coexistence.jsonl")).open("a") as out:out.write(json.dumps(row)+"\n")
        require(not errors,"workload changed during functional cell")

@contextmanager
def qualification_for(trees,case,*,functional_label=None):
    from guest import qualification
    allowed={"nominal","foreign-rid","foreign-serial","geometry","old-epoch","novalogs","withdraw","isolation-lost","full","power-cut","shared-irq","long-command","write-fault","block-retirement","p9-contention","shell-witness","console","separate-novalogs","hid-regression","manuals"}
    guard = None
    if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") or functional_label:
        require(case in allowed,"exclusive slot required for measurement")
        guard = lambda: observe(trees,functional_label or case)

    # Unwind the active guest context before relinquishing the common lock, even
    # when a foreground test driver stops its own child during lock contention.
    def terminate(signum, frame):
        raise SystemExit(128 + signum)
    previous = signal.signal(signal.SIGTERM, terminate)
    try:
        action="NovaFS "+functional_label if functional_label else "NovaFS 6F / "+case
        with qualification(trees,{},functional_guard=guard,action=action):
            if guard is None and case in ("large","stat-latency"):
                with observe(trees,case,exclusive=True):yield
            else:yield
    finally:
        signal.signal(signal.SIGTERM,previous)
