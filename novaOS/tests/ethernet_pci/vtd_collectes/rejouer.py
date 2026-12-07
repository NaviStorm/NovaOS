"""Rejeu public ou privé. Les complétions des fenêtres de pont sont hypothétiques."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import zipfile

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures/hardware"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def private(folder, reference):
    with zipfile.ZipFile(folder / (reference.name + ".zip")) as z:
        manifest = {}
        for line in z.read("SHA256SUMS").decode("ascii").splitlines():
            digest, name = line.split("  ", 1)
            require(name not in manifest, "Doublon dans le manifeste")
            manifest[name] = digest
        types = {"APIC", "DMAR", "HPET", "MCFG"}
        fichiers = {f"ACPI/{t}.bin" for t in types} | {"inventaire.json", "rapport.txt"}
        require(set(manifest) == fichiers and z.testzip() is None and len(z.infolist()) == len(set(z.namelist()))
                and set(z.namelist()) == set(manifest) | {"SHA256SUMS"}, "Archive")
        for n, digest in manifest.items():
            require(sha256(z.read(n)).hexdigest() == digest, "SHA-256 interne")
        data = json.loads(z.read("inventaire.json"))
        require(len(data["ACPI"]) == len(types) and {t["Signature"] for t in data["ACPI"]} == types,
                "Inventaire des quatre tables")
        for t in data["ACPI"]:
            b = z.read("ACPI/" + t["Signature"] + ".bin")
            require(len(b) >= 36 and b[:4].decode() == t["Signature"] and len(b) == struct.unpack_from("<I", b, 4)[0]
                    == t["Octets"] and sum(b) % 256 == 0 and sha256(b).hexdigest() == t["SHA256"], "ACPI")
        nodes = data["Topologie"]["Fonctions"]
        def bdf(p):
            return ("%04x:%02x:%02x.%x" % tuple(p[k] for k in ("Segment","Bus","Device","Fonction"))) if p else None
        addrs = {r["Noeud"]: bdf(r["PositionPCI"]) for r in nodes}
        observed = {addrs[r["Noeud"]]: (addrs.get(r["Parent"]), r["Materiel"]["CC"],
                   r["Materiel"]["VEN"], r["Materiel"]["DEV"], r["Materiel"]["SUBSYS"], r["Materiel"]["REV"])
                   for r in nodes if r["BusType"] == "PCI"}
        pub = json.loads((reference / "inventaire.json").read_bytes())
        require(data["Plateforme"]["Modele"] == pub["modele"] and data["Plateforme"]["BIOS"] == pub["bios"]
                and observed == {r["adresse"]: tuple(r[k] for k in
                ("parent_pci","classe","vendeur","produit","sous_systeme","revision")) for r in pub["pci"]}, "Projection PCI")
        return z.read("ACPI/DMAR.bin")


def bdf(address):
    seg, bus, df = address.split(":")
    dev, fun = df.split(".")
    return int(seg,16), int(bus,16), int(dev,16)*8+int(fun,16)


def hypothese(rows, variante):
    # Ces deux PC ont des ponts directement sur le bus racine. N'inventer aucun lien.
    used = {bdf(r["adresse"])[:2] for r in rows}
    args = []
    for r in rows:
        seg, bus, df = bdf(r["adresse"])
        fields = [seg, bus*256+df, int(r["classe"],16)]
        if fields[2] >> 8 == 0x0604:
            require(r["parent_pci"] is None, "Projection de pont imbrique non modelisee")
            children = {bdf(c["adresse"])[1] for c in rows if c["parent_pci"] == r["adresse"]}
            require(len(children) <= 1, "Bus secondaire ambigu")
            if children:
                secondary, = children
            else:
                choices = range(1,256) if variante == 0 else range(32,256)
                secondary = next(b for b in choices if (seg,b) not in used)
                used.add((seg,secondary))
            fields += [secondary,secondary]
        args.append(",".join(format(x,"x") for x in fields))
    return args


def run(exe, raw, args):
    return subprocess.check_output([exe.resolve(), *args], input=raw).decode().splitlines()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("executeur", type=Path)
    p.add_argument("--avant", type=Path)
    p.add_argument("--archives-privees", type=Path)
    a = p.parse_args()
    for ref, count, previous in (("msi-ge62-6qc",2,"REFUS Ambigu Structure { offset: 96, genre: 0, portee: Some(4) }"),
                                 ("dynabook-tecra-a50-j",4,"REFUS Table Entete")):
        folder = FIXTURES/ref
        public = {name: h for h, name in (line.split("  ", 1) for line in
                  (folder/"SHA256SUMS").read_text().splitlines())}
        require(set(public) == {"inventaire.json", "rapport.txt", "ACPI/DMAR.bin"}
                and all(sha256((folder/name).read_bytes()).hexdigest() == h for name,h in public.items()),
                "Manifeste public")
        data = json.loads((folder/"inventaire.json").read_bytes())
        raw = (folder/"ACPI/DMAR.bin").read_bytes()
        captures = [("synthetique", raw)]
        if a.archives_privees:
            actual = private(a.archives_privees,folder)
            require(actual != raw, "Confusion entre fixture et OEM")
            captures.append(("original-prive",actual))
        for mode, blob in captures:
            for variante in (0,1):
                args = hypothese(data["pci"],variante)
                if a.avant:
                    old = run(a.avant,blob,args)
                    require(old[0] == previous, old)
                    print(ref,mode,variante,"avant",*old)
                new = run(a.executeur,blob,args)
                require(new[0] == f"DRHD {count}" and new[-1].startswith("ADMISSION refus "), new)
                pci = {line.split()[1]: line.split()[2:] for line in new[1:-1]}
                require(len(pci) == len(data["pci"]), "Fonction PCI manquante")
                for row in data["pci"]:
                    seg,bus,df = bdf(row["adresse"])
                    unit = count
                    if (bus,df) == (0,16): unit = 1
                    if count == 4 and bus == 0 and df in (56,57): unit = df-54
                    rr = int((bus,df) == (0,16) or (count == 2 and (bus,df) == (0,160)))
                    require(pci[f"{seg:04x}:{bus*256+df:04x}"] == [f"U{unit}","RMRR",str(rr)],row["adresse"])
                print(ref,mode,variante,"apres",new[0],len(pci),"PCI",new[-1])
