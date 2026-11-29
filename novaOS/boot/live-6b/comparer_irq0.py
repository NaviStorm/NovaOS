"""Même panne IRQ0 au début de l'étape APIC, sur deux images de livraison intactes."""
import argparse
import json
import re
import struct
from pathlib import Path
from qualifier import b, attendre, etat_cpu

IMAGES = {"6b": "e687c26d8eaef6f21f4588b75720f4e76086504847daa572dbda9a75e92c3cd0",
          "6b1": "2739e8719378720af51f764e9b5b4191276689c25dc1214e38c90b611a198b62"}


def run(out, profile, image, elf, firmware, variables):
    if image.stat().st_size != 4005560320 or b["digest"](image) != IMAGES[profile]:
        raise ValueError("Empreinte de l'image de référence")
    syms = b["symboles"](elf, ("NOVA6B_PROGRES", "NOVA6A_JOURNAL"))
    addr = syms["NOVA6B_PROGRES"]
    topo = "2,sockets=1,cores=2,threads=1"
    opts = dict(cpu_model="max,-x2apic")
    with b["machine"](out / "localisation", image, firmware, variables, 384, topo, **opts) as q:
        q.call("cont")
        entry = int(attendre(rb"NOVA5Z EFI entree=([a-f0-9]+)")[1], 16)
    with b["machine"](out / "mesure", image, firmware, variables, 384, topo, **opts) as q:
        d = b["Debug"]()
        try:
            d.sock.settimeout(90)
            b["atteindre"](d, entry)
            sata0 = q.stats()
            b["atteindre"](d, syms["nova_start"])
            if d.command(f"Z2,{addr:x},8") != "OK":
                raise ValueError("Point d'observation des transitions indisponible")
            stages = []
            for _ in range(8):
                d.resume()
                stage = struct.unpack("<Q", b["gmem"](d, addr, 8))[0]
                stages.append(stage)
                if stage == 3:
                    break
            if stages[-1] != 3 or d.command(f"z2,{addr:x},8") != "OK":
                raise ValueError(f"Début de calibrage non observé {stages}")
            def hmp(cmd):
                return q.call("human-monitor-command", **{"command-line": cmd, "cpu-index": 0})
            def mask():
                value = hmp("i /b 0x21")
                match = re.search(r"(?:0x)?([0-9a-fA-F]{2})\s*$", value)
                if not match:
                    raise ValueError(f"Lecture du masque PIC {value!r}")
                return int(match[1], 16)
            before = mask()
            if before & 1:
                raise ValueError("IRQ0 déjà masquée")
            answer = hmp(f"o /b 0x21 0x{before | 1:x}")
            after = mask()
            if answer.strip() or after != before | 1:
                raise ValueError(f"Injection PIC du banc {answer!r} {before=} {after=}")
            q.call("cont")
            match = attendre(rb"NOVA6A journal=(0x[0-9a-f]+) refus=R(\d\d)", 115)
            q.call("stop")
            final = struct.unpack("<5Q", b["gmem"](d, addr, 40))
            expected = (3, 1, 1, 0, 0) if profile == "6b" else (15, 3, 3, 3, 3)
            journal = int.from_bytes(b["gmem"](d, syms["NOVA6A_JOURNAL"], 8), "little")
            if final != expected or int(match[1], 16) != journal or journal != (0x50017 if profile == "6b" else 31):
                raise ValueError(f"Journal après perte IRQ0 {final} {journal:#x}")
            sata1 = q.stats()
            if sata0 != sata1:
                raise ValueError("Compteurs SATA modifiés")
            b["enregistrer"]("comparaison.json", dict(image=IMAGES[profile], profil=profile,
                etapes=stages, imr_avant=before, imr_apres=after, journal=journal, final=final,
                sata_efi=sata0, sata_fin=sata1, cpu=etat_cpu(q), firmware=b["digest"](firmware)))
        finally:
            d.sock.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profil", choices=IMAGES)
    for name in ("image", "elf", "firmware", "variables", "sortie"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    out = a.sortie.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with b["qualification"](b["NOVA"].parents[1], {}):
        run(out, a.profil, *(x.resolve() for x in (a.image, a.elf, a.firmware, a.variables)))
