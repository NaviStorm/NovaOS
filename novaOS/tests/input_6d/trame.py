# SPDX-License-Identifier: MIT
"""Independent RGB reference for ASCII input cells and early kernel diagnostics."""
from functools import lru_cache
from pathlib import Path

PAPER = bytes((5, 12, 22))
INK = bytes((255, 255, 255))


class Raster:
    def __init__(self, width, height, historique=False):
        self.width, self.height = width, height
        self.w, self.zoom = max(
            ((8, max(1, min(width // 960, height // 680))),
             (12, min(width // 1440, height // 960))),
            key=lambda pair: (pair[0] * pair[1], pair[0]))
        if historique=="compacte":
            self.w,self.zoom=max([(8,1)]+[(w,min(width//x,height//y)) for w,x,y in
                ((8,1200,828),(10,1500,1012),(12,1800,1196))],key=lambda t:(t[0]*t[1],t[0]))
        elif not historique or historique=="fine":
            self.w,self.zoom=max([(8,1)]+[(w,min(width//x,height//y)) for w,x,y in
                ((8,1440,972),(9,1600,1080),(10,1760,1188),(12,2080,1404))],key=lambda t:(t[0]*t[1],t[0]))
            if not historique and (self.w,self.zoom)==(9,1) and height<1200:
                self.w=8
        self.dx = (self.w + 1) * self.zoom
        self.dy = 2 * self.dx
        self.stride = (self.w + 7) // 8
        directory = Path(__file__).resolve().parents[2] / "kernel/src/hardware/framebuffer"
        self.font = (directory / f"spleen-{self.w}x{2*self.w}.bin").read_bytes()

    def glyph(self, ch):
        """Full cell except the last two rows reserved for the caret."""
        if not " " <= ch <= "~":
            raise ValueError("ASCII witness required")
        start = (ord(ch) - 32) * 2 * self.w * self.stride
        rows = []
        for y in range(self.dy - 2):
            offset = start + y // self.zoom * self.stride
            rows.append(b"".join(
                INK if y // self.zoom < 2*self.w and x < self.w and
                self.font[offset + x//8] & (128 >> (x%8)) else PAPER
                for x in range(self.w + 1) for _ in range(self.zoom)))
        return b"".join(rows)


raster = lru_cache(maxsize=8)(Raster)
