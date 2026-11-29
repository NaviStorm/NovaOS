"""Observe rasterized glyphs independently of the guest's IPC and serial stream."""
import hashlib
import math
from pathlib import Path
import time
from iommu import require

FONT = {ch:bytes.fromhex(bitmap) for ch,bitmap in {
    "a":"00001e303e336e00", "q":"00006e33333e3078", " ":"0000000000000000",
    "h":"0706366e66666700", "e":"00001e333f031e00", "d":"3830303e33336e00",
    "l":"0e0c0c0c0c0c1e00", "p":"00003b66663e060f",
}.items()}
PAPER, INK = bytes((16,24,39)),bytes((232,241,251))

def glyph(ch):
    font=FONT[ch]
    return b"".join(INK if font[y//2] & (1<<(x//2)) else PAPER for y in range(16) for x in range(16))

def cell(a,q,wd,column,row,offset=0,height_px=16):
    x,y=16*(column+1),16+20*row+offset
    if a.arch=="aarch64":
        path=wd/"surface.ppm"
        q.call("screendump", filename=path.name)
        with path.open("rb") as src:
            require(src.readline()==b"P6\n","raster format")
            width,height=map(int,src.readline().split())
            require(src.readline()==b"255\n" and x+16<=width and y+height_px<=height,"surface dimensions")
            origin=src.tell()
            rgb=[]
            for line in range(height_px):
                src.seek(origin+3*((y+line)*width+x))
                rgb.append(src.read(48))
            return b"".join(rgb)
    base,width,height,pitch,shifts=a.surface
    require(x+16<=width and y+height_px<=height,"Limine surface dimensions")
    path=wd/"surface.bin"
    size=(height_px-1)*pitch+64
    q.call("pmemsave",val=base+pitch*y+4*x,size=size,filename=path.name)
    raw=path.read_bytes()
    require(len(raw)==size,"short framebuffer read")
    return bytes(raw[line*pitch+4*column+(shift//8)] for line in range(height_px)
                 for column in range(16) for shift in shifts)

def visible(a,q,wd,column,row,ch):
    expected=glyph(ch);end=time.monotonic()+2
    while cell(a,q,wd,column,row)!=expected:
        if time.monotonic()>=end:
            raise AssertionError(("glyph not displayed",column,row,ch))
    return time.perf_counter_ns()

def screen_test(a,q,c,wd,k,command,row):
    k.chord("ctrl","l")
    def cursor(column, present):
        expected=((INK if present else PAPER)*14 + PAPER*2)*2
        deadline=time.monotonic()+3
        while cell(a,q,wd,column,0,16,2)!=expected:
            require(time.monotonic()<deadline,"wrong caret pixels")
    cursor(5,True)
    k.text("ab"); cursor(7,True)
    k.chord("left"); cursor(6,True); cursor(7,False)
    k.chord("end"); k.chord("backspace"); k.chord("backspace"); cursor(5,True)
    k.chord("ctrl","o"); k.text("private"); visible(a,q,wd,5,0," "); cursor(5,True)
    k.chord("ctrl","c"); k.chord("ctrl","l"); cursor(5,True)
    row["checks"].extend(["32 caret pixels/move/erase","hidden input leaves data cell blank"])
    samples=[];reads=[]
    for _ in range(96):
        visible(a,q,wd,5,0," ")
        baseline=time.perf_counter_ns()
        cell(a,q,wd,5,0)
        reads.append((time.perf_counter_ns()-baseline)//1000)
        start=time.perf_counter_ns()
        k.q.key("a",True)
        end=visible(a,q,wd,5,0,"a" if a.layout=="us" else "q")
        samples.append((end-start)//1000)
        k.edge("a",False)
        k.chord("backspace")
    command("echo q","q\r\n")
    visible(a,q,wd,0,1,"q")
    k.chord("ctrl","l"); k.text("he"); k.chord("tab"); k.chord("tab")
    for expected_row,word in enumerate(("head","help"),start=1):
        for column,ch in enumerate(word):
            visible(a,q,wd,column,expected_row,ch)
    row["checks"].append("2048 independent pixels for both double-Tab candidates")
    row.update(pixel_samples_us=samples, capture_samples_us=reads, glyph_sha256=hashlib.sha256(glyph("q")).hexdigest(),
               source="QMP RAMFB screendump" if a.arch=="aarch64" else "Limine GOP at nova_start / QMP pmemsave")
    row["checks"].extend(["96 key-to-raster samples","256 independent output pixels","deletion clears glyph"])
