"""Observe rasterized glyphs independently of the guest's IPC and serial stream."""
import hashlib
import math
from pathlib import Path
import time
from iommu import require

from trame import INK, PAPER, raster


def capture(a, q, wd):
    if a.arch != "aarch64":
        return raster(*a.surface[1:3]), None
    path = wd / "surface.ppm"
    q.call("screendump", filename=path.name)
    with path.open("rb") as src:
        require(src.readline().strip()==b"P6", "raster format")
        width, height = map(int, src.readline().split())
        require(src.readline().strip()==b"255", "colour depth")
        return raster(width,height), src.tell()


def cell(a,q,wd,column,row,caret=False):
    font, origin = capture(a,q,wd)
    x = (column+1)*font.dx
    y = font.dx+row*font.dy+(font.dy-2 if caret else 0)
    height = 2 if caret else font.dy-2
    require(x+font.dx<=font.width and y+height<=font.height, "surface dimensions")
    if origin is not None:
        with (wd/"surface.ppm").open("rb") as src:
            rows = []
            for line in range(height):
                src.seek(origin+3*((y+line)*font.width+x))
                rows.append(src.read(3*font.dx))
            return b"".join(rows)
    base,_,_,pitch,shifts = a.surface
    path = wd/"surface.bin"
    size = (height-1)*pitch+4*font.dx
    q.call("pmemsave",val=base+pitch*y+4*x,size=size,filename=path.name)
    raw = path.read_bytes()
    require(len(raw)==size,"short framebuffer read")
    return bytes(raw[line*pitch+4*col+(shift//8)] for line in range(height)
                 for col in range(font.dx) for shift in shifts)


def visible(a,q,wd,column,row,ch):
    expected=a.raster.glyph(ch)
    end=time.monotonic()+2
    while cell(a,q,wd,column,row)!=expected:
        if time.monotonic()>=end:
            raise AssertionError(("glyph not displayed",column,row,ch))
    return time.perf_counter_ns()

def screen_test(a,q,c,wd,k,command,row):
    k.chord("ctrl","l")
    a.raster, _ = capture(a,q,wd)
    width = a.raster.dx
    count = width*(a.raster.dy-2)
    def cursor(column, present):
        expected=((INK if present else PAPER)*(width-1) + PAPER)*2
        deadline=time.monotonic()+3
        while cell(a,q,wd,column,0,caret=True)!=expected:
            require(time.monotonic()<deadline,"wrong caret pixels")
    cursor(5,True)
    k.text("ab"); cursor(7,True)
    k.chord("left"); cursor(6,True); cursor(7,False)
    k.chord("end"); k.chord("backspace"); k.chord("backspace"); cursor(5,True)
    k.chord("ctrl","o"); k.text("private"); visible(a,q,wd,5,0," "); cursor(5,True)
    k.chord("ctrl","c"); k.chord("ctrl","l"); cursor(5,True)
    row["checks"].extend([f"{2*width} caret pixels/move/erase","hidden input leaves data cell blank"])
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
    row["checks"].append(f"{8*count} independent pixels for both double-Tab candidates")
    row.update(pixel_samples_us=samples, capture_samples_us=reads, surface_size=[a.raster.width,a.raster.height], glyph_sha256=hashlib.sha256(a.raster.glyph("q")).hexdigest(),
               source="QMP RAMFB screendump" if a.arch=="aarch64" else "Limine GOP at nova_start / QMP pmemsave")
    row["checks"].extend(["96 key-to-raster samples",f"{count} independent output pixels","deletion clears glyph"])
