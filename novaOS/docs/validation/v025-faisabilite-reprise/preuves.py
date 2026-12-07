# SPDX-License-Identifier: MIT
"""Read existing project evidence offline. Never open devices or issue a grant."""
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys
import zipfile

HERE = Path(__file__).resolve().parent
HARDWARE = HERE.parents[2] / "tests/fixtures/hardware"
REPORT = HERE.parent / "v025-remise-ethernet/preuves-physiques.json"
HASH = "71f3d4dc57f0c5ce0396e28e426602c4e088ee5139815e860182edd7716622e2"
# Derived facts only. The public synthetic DMAR address fields are unsuitable.
CASES = {
    "Dynabook": ("dynabook-tecra-a50-j", 5,
        "c16000efc2ce07d70e3084b9cf63fc9687827bb4f8f607de2659d8c983ef9ccb",
        [(0x64000000, 0x68800000, 0x10)]),
    "MSI": ("msi-ge62-6qc", 3,
        "9fe721e1eee06627f2d7aa39f14c756736d6c7d8f76399f017f26509e49664f2",
        [(0x7a284000, 0x7a2a4000, 0xa0), (0x7b800000, 0x80000000, 0x10)]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def original(folder, key, flags, digest, ranges, units):
    with zipfile.ZipFile(folder / (key + ".zip")) as z:
        require(len(set(z.namelist())) == len(z.namelist()) == 7 and z.testzip() is None, "ZIP")
        seen = set()
        for line in z.read("SHA256SUMS").decode("utf-8-sig").splitlines():
            h, name = line.split(None, 1)
            require(sha256(z.read(name)).hexdigest() == h, "manifest")
            seen.add(name)
        require(seen == set(z.namelist()) - {"SHA256SUMS"}, "entries")
        b = z.read("ACPI/DMAR.bin")
    require(sha256(b).hexdigest() == digest, "private DMAR digest")
    require(b[:4] == b"DMAR" and int.from_bytes(b[4:8], "little") == len(b)
            and sum(b) % 256 == 0 and b[36:38] == bytes([38, flags]), "DMAR")
    i, rr, bases = 48, [], []
    while i < len(b):
        t, n = struct.unpack_from("<HH", b, i)
        require(n >= 16 and i+n <= len(b) and b[i+6:i+8] == bytes(2), "structure")
        if t == 0:
            bases.append(struct.unpack_from("<Q", b, i+8)[0])
        else:
            require(t == 1 and n == 32 and b[i+24:i+30] == bytes([1,8,0,0,0,0]), "scope")
            lo, hi = struct.unpack_from("<QQ", b, i+8)
            rr.append((lo, hi+1, 8*b[i+30]+b[i+31]))
        i += n
    require(sorted(rr) == ranges and sorted(bases) == sorted(units), "projection")


def check(folder=None):
    raw = REPORT.read_bytes()
    require(sha256(raw).hexdigest() == HASH, "physical evidence changed")
    machines = json.loads(raw)["machines"]
    for name, (key, flags, digest, ranges) in CASES.items():
        inv = json.loads((HARDWARE/key/"inventaire.json").read_text())
        require((inv["dmar"]["largeur"], inv["dmar"]["drapeaux"]) == (39,flags), "flags")
        units = machines[name]["drhd"]
        require(len(units) == (4 if name == "Dynabook" else 2), "units")
        if folder is not None:
            original(folder, key, flags, digest, ranges, [int(a,16) for a in units])
        print(name, "HAW=39", f"flags={flags:02x}", "opt_in="+str((flags >> 2) & 1))
        for a,b,rid in ranges:
            print(f"  RMRR [{a:x},{b:x}) SID={rid:04x} bytes={b-a}")
        for addr,v in sorted(units.items()):
            ver,c,e,g = (int(v[k],16) for k in ("VER","CAP","ECAP","GSTS"))
            cap = tuple((c >> k) & 1 for k in (5,6,54,55,63))
            ext = tuple((e >> k) & 1 for k in (1,3,52))
            require(cap == (1,1,1,1,0) and ext == (1,1,0), "capabilities")
            require(ver == (0x40 if name == "Dynabook" and int(addr,16)==0xfed90000
                            else 0x10), "version")
            require(g == (0x40000000 if name == "Dynabook" else 0), "status")
            print(f"  {addr[-8:]} VER={ver:02x} CAP={c:x} ECAP={e:x} GSTS={g:08x}")
        print("  PMR,DR,DW,QI,IR advertised. ESRTPS,ADMS not advertised.")
        print("  Historical sample only. PMEN, ranges and continuous protection UNKNOWN.")
    print("Private originals:", "checked" if folder else "not opened (public replay)")


if __name__ == "__main__":
    require(len(sys.argv) in (1,2), "usage: preuves.py [private archive directory]")
    check(Path(sys.argv[1]) if len(sys.argv)==2 else None)
