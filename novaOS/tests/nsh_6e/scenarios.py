"""Synthetic public stimuli, independent device counters, targeted negative cases."""
import math
import re
import time
from live import emulator_cpu_seconds
from iommu import require

def functional(a, c, k, command, row):
    fr = a.layout == "fr"
    checks = row["checks"]
    command("help","echo")
    punctuation="[]|{}@#&()_+=~^"
    command("echo -- '"+punctuation+"'", punctuation+"\r\n")
    command("nsh --help","Syntaxe" if fr else "Usage")
    command("nsh --version","0.20.0")
    command("man echo","echo")
    command("ls --version","nova-cli 0.20.0")
    command("ls --help","Syntaxe" if fr else "Usage")
    require(c.log.count(b"NSH6E document image=")==2,"two isolated documentation ELFs")
    command("ls","accès refusé" if fr else "access denied")
    command("echo $?", "5\r\n")
    command("mauvaisecommande","commande inconnue" if fr else "unknown command")
    command("echo $?","127\r\n")
    command("false")
    command("echo $?","1\r\n")
    command("nsh -c 'echo NovaOS'","NovaOS\r\n")
    checks.extend(["help/version/manual","ELF documentation","denied storage","unknown=127","false=1","nested nsh -c"])

    k.text("he"); start=len(c.log)
    k.chord("tab"); k.chord("tab")
    c.until(b"\r\nhead\r\nhelp\r\n",start,timeout=3)
    k.chord("ctrl","c")
    checks.append("ambiguous double Tab across physical releases")
    k.text("ec");k.chord("tab");command(" ok","ok\r\n")
    k.text("echo acX");k.chord("left");k.chord("delete");k.chord("left");k.text("b")
    command("","abc\r\n")
    k.text("cho ax");k.chord("home");k.text("e");k.chord("end");k.chord("backspace")
    command("","a\r\n")
    if fr:
        k.text("echo é");k.chord("bracket_left");k.text("e");command("€","éê€\r\n")
        k.text("echo é");k.chord("left");k.text("à");command("","àé\r\n")
    else:
        command("echo QwAz","QwAz\r\n")
    checks.extend(["Tab completion","insert/delete/left/home/end/backspace","layout/Unicode"])

    k.text("echo public");k.chord("ctrl","r");command("","public\r\n")
    k.text("echo draft");k.chord("up");k.chord("down");command("","draft\r\n")
    k.chord("up");command("","public\r\n")
    command("history","echo public")
    k.chord("ctrl","o")
    private_offset=len(c.log)
    command("demo=opaque")
    history=command("history")
    require(b"opaque" not in c.log[private_offset:] and b"echo draft" not in history,"sensitive data or implicit argument retention")
    k.chord("ctrl","o")
    k.text("if true; then"); mark=len(c.log); k.chord("ret"); c.until(b"[*]> ",mark)
    command("another=unprinted; fi")
    require(b"unprinted" not in c.log[private_offset:],"private continuation disclosed")
    k.chord("ctrl","o"); command("echo --sensitivevalue")
    require(b"sensitivevalue" not in c.log[private_offset:],"error exposed a private option")
    checks.extend(["private option redacted","private multiline input","history Up/Down","private draft restored","private entry unprinted","argument history opt-in"])

    k.text("echo abandoned");start=len(c.log);k.chord("ctrl","c");c.until(b"^C\r\n",start)
    command("echo $?","130\r\n")
    k.text("echo a");k.chord("ctrl","l");command("b","ab\r\n")
    k.text("echo acx");k.chord("left");k.chord("ctrl","d");command("","ac\r\n")
    k.text("while true; do echo running; done")
    offset=len(c.log);k.chord("ret");c.until(b"\r\nrunning\r\n",offset)
    k.chord("ctrl","c");c.until(b"nsh> ",c.log.index(b"\r\nrunning\r\n",offset)+11)
    command("echo $?","130\r\n")
    checks.extend(["Ctrl+C draft","Ctrl+C running interpreter","Ctrl+L redraw","Ctrl+D deletes at cursor"])
    # Change the message language independently of the physical layout.
    command("LANG=en" if fr else "LANG=fr")
    command("nsh --help","Usage" if fr else "Syntaxe")
    command("echo --bad","invalid argument" if fr else "argument invalide")
    mark=len(c.log);k.chord("ctrl","d")
    c.until(("Session closed." if fr else "Session fermée.").encode(),mark)
    checks.extend(["LANG switches live","localized error","Ctrl+D on empty prompt"])

def endurance(a,q,c,k,command,row):
    # One character per sample followed by editing and command execution; no growing input line.
    samples=[]
    cpu=emulator_cpu_seconds(q);wall=time.monotonic()
    for i in range(256):
        start=len(c.log); begin=time.perf_counter_ns()
        k.q.key("e",True);c.until(b"e",start)
        samples.append((time.perf_counter_ns()-begin)//1000)
        k.edge("e",False)
        k.text("cho ok");command("","ok\r\n")
    row.update(samples_us=samples, wall_s=round(time.monotonic()-wall,4),cpu_s=round(emulator_cpu_seconds(q)-cpu,4))
    ordered=sorted(samples)
    row["p50_us"]=ordered[math.ceil(.5*len(ordered))-1]
    row["p99_us"]=ordered[math.ceil(.99*len(ordered))-1]
    row["checks"].append("256 completed echo commands")

def exercise(a,q,c,wd,box,k,command,row):
    if a.case=="functional":
        functional(a,c,k,command,row)
    elif a.case=="history-quota":
        for number in range(70):
            k.text(f"echo h{number:02}"); k.chord("ctrl","r"); command("",f"h{number:02}\r\n")
        history=command("history")
        entries=[line.split(b"  ",1)[1] for line in history.splitlines() if re.match(rb"^\d+  ",line)]
        expected=[f"echo h{n:02}".encode() for n in range(7,70)]+[b"history"]
        require(entries==expected,"history evicted or reordered the wrong line")
        row["history_entries"]=len(entries)
        row["checks"].append("70 distinct public lines; oldest evicted at configured 64")
    elif a.case in ("revoke","owner-lost"):
        command("echo alive","alive\r\n")
        if a.case=="owner-lost":
            k.chord("ctrl","d")
            c.until(b"Session closed.")
        else:
            k.text("echo pending")
    elif a.case=="exit-code":
        k.text("exit 7"); mark=len(c.log); k.chord("ret")
        c.until(b"Session closed." if a.layout=="us" else "Session fermée.".encode(),mark)
        row["checks"].append("explicit shell status 7")
    elif a.case=="endurance":
        endurance(a,q,c,k,command,row)
    elif a.case=="pixels":
        from surface import screen_test
        screen_test(a,q,c,wd,k,command,row)
    elif a.case=="disconnect":
        command("echo alive","alive\r\n")
        k.text("echo pending")
        row["checks"].append("unplug with unfinished line")
    elif a.case=="console":
        from operator_console import interact
        interact(q,c,k,a.window)
    else:
        raise ValueError(a.case)
