"""Archiver ou relire les preuves 6B.1 sans extraire de chemin fourni par une archive."""
import argparse
import gzip
import hashlib
import io
import json
import re
import struct
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live-6a"))
from pixels import png, verifier

PROFILS = {"1": 1, "2": 2, "4-smt": 4, "6-discontinus": 6, "8-smt": 8, "16": 16}
CAS = list(PROFILS) + [f"panne-{n}" for n in range(5, 14)]
IMAGE = "2739e8719378720af51f764e9b5b4191276689c25dc1214e38c90b611a198b62"
PANNES = "17df2d1921d90d23da9862a9d8f7bc322c90269b9ac863c69373cc59ff54335d"
FICHIERS = ("qualification.json", "compteurs-qmp.jsonl", "serie.log", "madt.bin",
            "transactions.log", "terminal.ppm", "terminal.png")


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def archiver(build, archive):
    with archive.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w") as tar:
        def ajouter(nom, data):
            entry = tarfile.TarInfo(nom)
            entry.size = len(data)
            tar.addfile(entry, io.BytesIO(data))
        for cas in CAS:
            root = build / "qualification" / cas / "mesure"
            for p in [root / f for f in FICHIERS] + sorted(root.glob("pt-*.bin")):
                ajouter(f"{cas}/{p.name}", p.read_bytes())
            a, b = ((root / (n + ".ppm")).read_bytes() for n in ("terminal", "stable"))
            exiger(a == b, f"{cas} écran instable")
            ajouter(f"{cas}/stable.sha256", hashlib.sha256(b).hexdigest().encode())
        for n in ("6b", "6b1"):
            root = build / ("pic-" + n) / "mesure"
            for f in ("comparaison.json", "serie.log", "compteurs-qmp.jsonl"):
                ajouter(f"comparaison-{n}/{f}", (root / f).read_bytes())
        for f in ("non-regression.log", "calcul-aarch64-apple-darwin.log",
                  "calcul-x86_64-apple-darwin.log", "registre-abi.log"):
            ajouter("regression/" + f, (build / f).read_bytes())


def relire(archive):
    # Accès en flux, aucune écriture locale. Les captures PPM sont compressées par le tar.gz.
    with tarfile.open(archive, mode="r|gz") as tar:
        data = {}
        total = 0
        for m in tar:
            total += m.size
            exiger(m.isfile() and 0 <= m.size <= 8 << 20 and total <= 128 << 20
                   and m.name not in data and not m.name.startswith("/") and ".." not in m.name.split("/"),
                   "Membre imprévu ou archive hors budget")
            data[m.name] = tar.extractfile(m).read()
    for cas in CAS:
        def contenu(n):
            return data[f"{cas}/{n}"]
        info = json.loads(contenu("qualification.json"))
        panne = int(cas.split("-")[1]) if cas.startswith("panne-") else 0
        refusal = 5 <= panne <= 11
        n = PROFILS.get(cas, 2)
        mask = (1 << n) - 1
        cal = info["calibrage"]
        exiger(info["image"] == (PANNES if panne else IMAGE) and len(cal) == 18, cas)
        exiger(info["journal"] == (0x50017 if refusal else 31) and
               info["masques"] == ([1, 1, 0, 0] if refusal else [mask] * 4), cas + " verdict")
        exiger(cal[4] == {5:1, 6:2, 7:3, 8:4, 9:5, 10:6, 11:7}.get(panne, 0), cas + " cause")
        if not refusal:
            delta = {1:cal[9]-cal[8], 2:cal[8]-cal[9], 3:(cal[9]-cal[8])%60}[cal[2]]
            exiger(delta > 0 and (cal[6]-cal[7])*16*cal[5]//delta == cal[12] and
                   2 <= cal[15] <= info["irq_locales"], cas + " minuterie")
            exiger("divide by 16" in info["lapic_qmp"], cas + " registre du modèle")
        cpus = info["cpu"]
        exiger(len(cpus) == n and sorted(c["apic"] for c in cpus) == sorted(c["apic"] for c in info["madt"]),
               cas + " identité MADT/QOM")
        table = contenu("madt.bin")
        exiger(table[:4] == b"APIC" and len(table) == struct.unpack_from("<I", table, 4)[0]
               and sum(table) % 256 == 0, cas + " table ACPI")
        active = [c for c in cpus if not refusal or c["apic"] == info["bsp_apic"]]
        stacks = set()
        for cpu in active:
            regs = cpu["registres"]
            exiger("HLT=1" in regs and not int(re.search(r"RFL=([0-9a-f]+)", regs)[1], 16) & 512, cas + " CPU")
            stacks.add(int(re.search(r"RSP=([0-9a-f]+)", regs)[1], 16))
        exiger(len(stacks) == len(active), cas + " piles")
        pp = info["pages"]
        exiger(pp["wp"] and pp["nxe"] and sum(pp["groupes"].values()) == 1373
               and all(len(contenu(f"pt-{addr:x}.bin")) == 4096 for addr in pp["tables"]), cas + " pages")
        counters = contenu("compteurs-qmp.jsonl").splitlines()
        exiger(len(counters) == 2, cas + " relevés QMP")
        for row in counters:
            disk, = (v for v in json.loads(row) if v["device"] == "interne")
            stats = {k:v for k,v in disk["stats"].items() if k.endswith(("_bytes", "_operations"))}
            exiger(stats == info["sata_efi"] == info["sata_fin"], cas + " SATA")
        for line in contenu("transactions.log").decode().splitlines():
            m = re.fullmatch(r"pci_cfg_write qemu-xhci ([0-9a-f:.]+) @0x4 <- (0x[0-9a-f]+)", line)
            exiger(m and info["pci"]["0000:" + m[1]]["cmd"] == int(m[2], 16), cas + " trace")
        screen = contenu("terminal.ppm")
        exiger(verifier(screen, info["lignes"], hauteur=366) == info["surface"]
               and png(screen) == contenu("terminal.png")
               and hashlib.sha256(screen).hexdigest().encode() == contenu("stable.sha256"), cas + " pixels")
        print(f"{cas}: {n} CPU, A{cal[4]:02}, {info['surface'][2]} pixels, delta SATA nul")
    for name, want in (("6b", [3,1,1,0,0]), ("6b1", [15,3,3,3,3])):
        v = json.loads(data[f"comparaison-{name}/comparaison.json"])
        exiger(v["imr_avant"] == 254 and v["imr_apres"] == 255 and v["final"] == want and
               v["sata_efi"] == v["sata_fin"], "Comparaison IRQ0 " + name)
    for arch in ("aarch64","x86_64"):
        for cpu in (1,2,4):
            exiger(f"OK — {arch}-smp-test-{cpu}cpu".encode() in data["regression/non-regression.log"],
                   "Régression SMP")
        exiger(b"3 passed; 0 failed" in data[f"regression/calcul-{arch}-apple-darwin.log"], "Calcul")
    exiger(b"Ran 9 tests" in data["regression/registre-abi.log"] and b"48 selecteurs" in
           data["regression/registre-abi.log"], "Registre ABI")
    print("15 scénarios, comparaison IRQ0 des deux images, 6 régressions SMP et registre ABI vérifiés")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--depuis", type=Path, help="Construire une archive neuve depuis le banc")
    a = p.parse_args()
    if a.depuis:
        archiver(a.depuis, a.archive)
    relire(a.archive)
