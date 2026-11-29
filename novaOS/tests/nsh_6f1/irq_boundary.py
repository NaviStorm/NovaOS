"""Observe an actual MSI-X handler in service when the owner requests withdrawal."""
from concurrent.futures import ThreadPoolExecutor
import subprocess
import time

from contextlib import chdir
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

spec=spec_from_file_location("nova5e_observer",Path(__file__).resolve().parents[2]/"boot/diagnostic-5e/banc.py")
observer=module_from_spec(spec)
spec.loader.exec_module(observer)
from oracle import require


def withdraw_at_handler(q, domain, wd, elf, role, publish):
    handler, vector, key = {"hid": ("shared_hid_entry", 0x54, "shift"),
                            "disk": ("disk_entry", 0x51, "ret")}[role]
    name = "novaos::arch::x86_64::interrupts::"+handler
    listing = subprocess.check_output(["llvm-nm","-C","--defined-only",elf],text=True)
    address, = [int(line.split()[0],16) for line in listing.splitlines() if line.endswith(" "+name)]
    q.call("stop")
    with chdir(wd):
        dbg = observer.Debug()
    def input_after_resume():
        deadline=time.monotonic()+5
        while not q.call("query-status")["running"]:
            require(time.monotonic()<deadline,"debug observer did not resume")
            time.sleep(.002)
        q.key(key,True)
    try:
        dbg.watch(address)
        with ThreadPoolExecutor(max_workers=1) as pool:
            event=pool.submit(input_after_resume)
            dbg.resume()
            event.result()
        require(dbg.pc()==address,"unexpected interrupt entry PC")
        lapic=domain.lapic_without()
        require(vector in lapic["ISR"],"target IRQ not in service")
        publish()
        dbg.remove(address)
    finally:
        dbg.sock.close()
    q.call("cont")
    q.key(key,False)
    return dict(handler=handler,pc=hex(address),vector=vector,lapic=lapic)
