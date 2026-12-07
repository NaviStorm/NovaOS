"""Native 6E sessions; import the unchanged authority, controllers and DMA observer from 6D."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import select
import subprocess
import shutil
import sys
import time

LAB = Path(__file__).resolve().parents[1] / "input_6d"
sys.path.insert(0, str(LAB))
import arm_live
from guest import qualification
from iommu import require
from live import Controller, Handoff, machine
from observer import validate

@contextlib.contextmanager
def keyboard(a):
    profile = "input-usb-nsh-" + a.layout
    if a.arch == "aarch64":
        with arm_live.machine(a.tmp, a.tmp / (a.arch+"-"+profile+".iso"),
                              token=b"INPUT6D native request",display="cocoa" if a.window else "none") as parts:
            yield parts
    else:
        a.observe_video = a.case == "pixels"
        a.display = "cocoa" if a.window else "none"
        with machine(a, profile) as (q, d, c, wd):
            baseline = q.disk()
            q.call("device_add", driver="usb-kbd", id="keyboard", bus="input6d.0", port="1")
            q.call("cont")
            yield q, d, Controller(d), c, wd, baseline

class FocusExit:
    """Read the kernel witness in ordinary RAM outside every xHCI mapping."""
    def __init__(self,q,d,elf):
        nm=subprocess.check_output(["llvm-nm","--defined-only","-S",elf], text=True)
        symbol,=[s.split() for s in nm.splitlines() if s.endswith(" NOVA6E_FOCUS_LEFT")]
        require(int(symbol[1],16)==8,"focus witness width")
        text=q.call("human-monitor-command", **{"command-line":"gva2gpa 0x"+symbol[0]}).strip()
        self.pa=int(text.split()[-1],16)
        low,high=getattr(d,"system_ram",(0,256<<20))
        require(low<=self.pa and self.pa!=0 and self.pa+8<=high and self.pa%8==0 and
                (self.pa+8<=d.root or self.pa>=d.root+(2<<20)), "focus witness ownership")
        self.domain=d
        require(not self.left(), "stale focus")
    def left(self):
        value=self.domain.u64(self.pa)
        require(value in (0,1),"invalid focus state")
        return bool(value)

def wait_counter(box, target, focus=None):
    deadline = time.monotonic() + 4
    while box.get(41) < target:
        if focus is not None and focus.left(): return
        if time.monotonic() >= deadline:
            raise TimeoutError(("HID", target, box.get(41), box.get(0)))
        time.sleep(.001)

class Keys:
    def __init__(self, q, box, layout, focus):
        self.q, self.box, self.layout, self.focus = q, box, layout, focus

    def edge(self, key, pressed):
        # QEMU's usb-kbd queues the Set 1 prefix and the extended key separately.
        # Wait for both completions before offering another edge to its finite FIFO.
        extended = key in {"alt_r", "left", "right", "up", "down", "home", "end", "delete"}
        target = self.box.get(41) + (2 if extended else 1)
        self.q.key(key, pressed)
        wait_counter(self.box, target, self.focus)

    def chord(self, *keys):
        for key in keys:
            self.edge(key, True)
        for key in reversed(keys):
            self.edge(key, False)

    def char(self, char):
        fr = self.layout == "fr"
        if char.isascii() and char.isalpha():
            lower = char.lower()
            key = {"q":"a","a":"q","w":"z","z":"w","m":"semicolon"}.get(lower, lower) if fr else lower
            return self.chord(*(["shift"] if char.isupper() else []), key)
        if char.isascii() and char.isdigit():
            return self.chord(*(["shift"] if fr else []), char)
        common = {" ":"spc","\n":"ret","\r":"ret","\t":"tab","\x7f":"backspace","\b":"backspace"}
        if char in common:
            return self.chord(common[char])
        if ord(char) in (3,4,12,15,18):
            return self.chord("ctrl", chr(ord(char)+96))
        if fr and char in "âêîôûÂÊÎÔÛäëïöüÄËÏÖÜÿŸ":
            import unicodedata
            letter, accent = unicodedata.normalize("NFD", char)
            self.chord(*(["shift"] if accent == "\u0308" else []), "bracket_left")
            return self.char(letter)
        if fr and char == "¨":
            self.chord("shift","bracket_left")
            return self.chord("spc")
        keys = ({"é":("2",),"è":("7",),"à":("0",),"ç":("9",),"€":("alt_r","e"),
                 "-":("6",),";":("comma",),"'":("4",),'"':("3",),"=":("equal",),
                 "$":("bracket_right",),"?":("shift","m"),"/":("shift","dot"),"!":("slash",)}
                if fr else {"-":("minus",),";":("semicolon",),"'":("apostrophe",),'"':("shift","apostrophe"),
                            "=":("equal",),"$":("shift","4"),"?":("shift","slash"),"/":("slash",),"!":("shift","1")})
        if fr:
            for key, plain, shifted in zip(("1","5","8","minus","equal","bracket_right","backslash","apostrophe","grave_accent","comma","dot","slash","less","m"),
                    "&(_)=\u0024*ù²;:!<,", "158°+£µ%²./§>?"):
                keys.setdefault(plain,(key,))
                keys.setdefault(shifted,("shift",key))
            for key, char_out in zip(("2","3","4","5","6","7","8","9","0","minus","equal"), "~#{[|\u0060\\^@]}"):
                keys[char_out]=("alt_r",key)
        else:
            for key, plain, shifted in zip(("1","2","3","4","5","6","7","8","9","0","minus","equal","bracket_left","bracket_right","backslash","semicolon","apostrophe","grave_accent","comma","dot","slash"),
                    "1234567890-=[]\\;'\u0060,./", "!@#$%^&*()_+{}|:\"~<>?"):
                keys.setdefault(plain,(key,))
                keys.setdefault(shifted,("shift",key))
        if char in keys:
            return self.chord(*keys[char])
        raise ValueError("character unavailable in keyboard map")

    def text(self, text):
        for char in text:
            self.char(char)

def withdraw(q, d, hc, box, keys):
    left=keys.focus.left()
    if not left: keys.edge("shift", True)
    q.call("stop")
    before = box.get(41)
    box.set(0, 4)
    q.call("cont")
    if left:
        q.key("shift", True)
    q.key("shift", False)
    box.await_state(5)
    last = box.get(41)
    require(last in (before, before+1), "withdrawal boundary")
    hc.events = box.get(40)
    require((d.u64(hc.ir+24)&~15)==hc.io("event")+16*(hc.events%256), "event consumer")
    receipt = hc.revoke()
    cookie = receipt["consumer"] if getattr(d,"kind",1)==2 else d.u32(d.root+7*4096)
    box.set(42,cookie)
    box.set(0,6)
    box.await_state(8)
    return dict(focus_exit_observed=left, before=before, drained=last, receipt=receipt)

def run(a):
    arm = a.arch=="aarch64"
    with keyboard(a) as (q,d,hc,c,wd,baseline):
        box = Handoff(q,d,a.elf)
        q.call("stop")
        d.verify()
        focus=FocusExit(q,d,a.elf)
        box.grant(hc,"nominal")
        q.call("cont")
        c.until(b"nsh> ", timeout=25)
        box.await_state(3)
        keys = Keys(q,box,a.layout,focus)
        row = {"arch":a.arch, "layout":a.layout,"case":a.case,"checks":[]}
        def check_command(command, expect=None):
            keys.text(command)
            # Previous redraws may still be in the UART socket even after USB
            # completion. Drain to a quiet boundary before injecting ENTER.
            deadline=time.monotonic()+2
            while select.select([c.s],[],[],.020)[0]:
                data=c.s.recv(65536)
                if not data or time.monotonic()>deadline: raise TimeoutError("no idle command boundary")
                c.log.extend(data)
            cursor=len(c.log)
            keys.chord("ret")
            c.until(b"\r\n", cursor)
            # Synchronize against the next prompt following the ENTER rather than
            # a cursor redraw emitted while typing.
            mark=c.log.index(b"\r\n", cursor)+2
            c.until(b"nsh> ", mark)
            output=bytes(c.log[mark:c.log.index(b"nsh> ",mark)])
            if expect is not None:
                require(expect.encode() in output, f"{command!r} output {output!r}")
            return output
        if a.case=="witness":
            owner=int(check_command("echo $$").strip())
            check_command("ls --version","nova-cli 0.20.0")
            check_command("echo $?","0\r\n")
            doc=re.search(rb"NSH6E document image=(\d+) enfant=(\d+) flux=(\d+)",c.log)
            require(doc is not None and int(doc[2])!=owner and int(doc[3])==6,"isolated documentation child")
            media=(a.tmp/f"{a.arch}-input-usb-nsh-{a.layout}.iso") if arm else wd/"pio.fat"
            [actor]=a.elf.parent.glob("build/novaos-*/out/nsh.elf")
            elf_bytes=actor.read_bytes()
            kernel=a.elf.read_bytes()
            require(elf_bytes[:4]==b"\x7fELF" and elf_bytes in kernel,"packaged shell image")
            with media.open("rb") as src: row["media_sha256"]=hashlib.file_digest(src,"sha256").hexdigest()
            row.update(shell_pid=owner,document_image=int(doc[1]),document_pid=int(doc[2]),child_ports=int(doc[3]),
                       shell_sha256=hashlib.sha256(elf_bytes).hexdigest(),kernel_sha256=hashlib.sha256(kernel).hexdigest())
            row["checks"].extend(["kernel contains packaged nsh ELF","echo $$ from foreground process","separate document child completed"])
        elif a.case=="smoke":
            check_command("echo NovaOS", "NovaOS\r\n")
            row["checks"].append("echo")
        else:
            from scenarios import exercise
            exercise(a,q,c,wd,box,keys,check_command,row)
        if a.case in ("disconnect","owner-lost"):
            if a.case=="disconnect": q.call("device_del",id="keyboard")
            c.until(b"INPUT6D terminal Err(", timeout=12)
            box.await_state(7)
            row["quarantine"]=True
            if a.case=="disconnect": require(b"Keyboard unavailable. Pending input discarded." in c.log,"lost input not discarded")
            row["checks"].append("unreturned mappings quarantined")
        else:
            if a.case in ("exit-code","functional"):
                deadline=time.monotonic()+3
                while not focus.left():
                    require(time.monotonic()<deadline,"missing independent focus exit")
                    time.sleep(.002)
            row["retirement"]=withdraw(q,d,hc,box,keys)
            if a.case=="console":
                # Do not retain or quote any operator input in a test log, even on failure.
                from operator_console import terminal_result
                status=terminal_result(c.s)
                require(q.disk()==baseline and (wd/"internal.raw").read_bytes()==bytes(1<<20),"storage change")
                return status
            expected = b"Err(7)" if a.case=="exit-code" else b"Ok(())"
            c.until(b"INPUT6D terminal "+expected, timeout=15)
            if a.case in ("exit-code","functional"):
                require(row["retirement"]["focus_exit_observed"],"shell did not exit independently of owner")
            if a.case=="revoke":
                require(b"Keyboard unavailable. Pending input discarded." in c.log and b"\r\npending\r\n" not in c.log,"revoked draft committed")
                row["checks"].append("withdrawal discarded an unfinished command")
            if a.case=="exit-code": require(b"NSH6E exit=7" in c.log,"incorrect exit status")
        row["storage_before"],row["storage_after"]=baseline,q.disk()
        require(baseline==q.disk(),"internal I/O")
        require((wd/"internal.raw").read_bytes()==bytes(1<<20),"internal medium changed")
        row["storage_sha256"]=hashlib.sha256((wd/"internal.raw").read_bytes()).hexdigest()
        trace=(wd/"trace").read_text()
        row["translations"]=validate(trace,d,arm)
        if a.dma_record:
            from observer import preserve
            preserve(a.dma_record,trace,d,arm)
        text=c.log.decode(errors="replace")
        heap=re.search(r"NSH6E pages peak=(\d+) last=(\d+)",text)
        require(heap is not None,"missing shell page counters")
        row["peak_pages"],row["last_pages"]=map(int,heap.groups())
        row["pages"]=re.search(r"INPUT6D pages [^\r\n]+",text).group(0)
        row["actors"]=re.search(r"INPUT6D actors [^\r\n]+",text).group(0)
        require(row["actors"].endswith("Exit(0))"),"unauthorized session probe")
        return row

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arch", choices=("x86_64","aarch64"))
    p.add_argument("layout", choices=("fr","us"))
    p.add_argument("case", choices=("smoke","witness","functional","exit-code","disconnect","revoke","owner-lost","history-quota","endurance","pixels","console"))
    p.add_argument("--window", action="store_true", help="operator input from focused QEMU Cocoa window")
    p.add_argument("--result", type=Path)
    p.add_argument("--dma-record", type=Path,help="retain only decoded synthetic IOMMU translations")
    a=p.parse_args()
    if a.window and a.case!="console": p.error("--window requires console")
    if a.case=="console" and (a.result or a.dma_record): p.error("operator mode never exports a transcript")
    a.tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    worktrees=LAB.parents[3]
    scratch=(worktrees/"tmp").resolve(strict=True)
    require(a.tmp!=scratch and a.tmp.is_relative_to(scratch) and a.tmp.is_dir(),"private scratch directory required")
    require(shutil.disk_usage(a.tmp).free>=30*(1<<30),"30 GiB reserve")
    for path in (a.result,a.dma_record):
        if path is not None:
            require(path.resolve().is_relative_to(a.tmp) and not path.is_symlink() and
                    (not path.exists() or path.is_file()),"regular campaign output required")
    a.base=Path(os.environ.get("NOVA_BASE5J",worktrees/"diagnostic-uefi-phase5j/novaOS/build"))
    target="x86_64-unknown-none" if a.arch=="x86_64" else "aarch64-unknown-none-softfloat"
    a.elf=a.tmp/"cargo"/target/"release/novaos"
    with qualification(worktrees,{}) as _:
        result=run(a)
    if a.case=="console" and result:
        print(f"nsh / {a.arch} / {a.layout} / status {result}")
        raise SystemExit(result)
    if a.result:
        a.result.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print(a.arch,a.layout,a.case,"OK")

if __name__=="__main__":
    main()
