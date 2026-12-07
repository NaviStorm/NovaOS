"""Observation des jalons 6C sur VM suspendue, sans écrire dans l'invité."""
from pathlib import Path
import struct
import sys

BOOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOOT / "live-6b"))
from qualifier import b
from image import segments
from support import require, ESP
sys.path.insert(0, str(BOOT / 'diagnostic-5p'))
from origine import provenance
from temoin_usb import partition
from observation import plages, _register


class ArretObserve(Exception):
    """Le gestionnaire de contexte ferme QEMU au point observé."""


class Collecte:
    def __init__(self, build, supports, iommu=False):
        self.iommu = iommu
        self.reserve = None
        self.couper = False
        self.sata_entree = None
        self.incident = None
        self.perdu = False
        self.autres_usb = {}
        self.pe = (build / 'stage/BOOTX64.EFI').read_bytes()
        self.protection = {}
        self.supports = supports
        self.processus = None
        self.debut = []
        self.evenements = []
        self.liaison = None
        self.classes = []
        elf = build / "rust/x86_64-unknown-none/release/novaos"
        require(segments(elf.read_bytes()) == segments((build / "stage/NOVAOS.ELF").read_bytes()),
                "ELF symbolisé distinct des segments amorcés")
        self.symboles = b["symboles"](elf, ("NOVA6C_EVENEMENTS_V1", "NOVA6C_SATURE"))

    def options(self):
        return dict(supports=self.supports, iommu=self.iommu, reserve=self.reserve)

    def association(self, q):
        devices = [d for bus in q.call("query-pci") for d in bus["devices"]]
        ctl = [d for d in devices if d.get("qdev_id") == "usb" and d["class_info"]["class"] == 0x0c03]
        require(len(ctl) == 1, "Contrôleur indéterminé")
        self.classes = sorted(d["class_info"]["class"] for d in devices)
        block = [r for r in q.call("query-block") if r.get("device", "").startswith("media")]
        sets = q.call("query-fdsets")
        ports = []
        for i, f in enumerate(self.supports, 1):
            nom = f"media{i}"
            rows = [r for r in block if r["device"] == nom]
            require(len(rows) == 1, "Backend du support disparu")
            r = rows[0]
            require(r["inserted"]["ro"] and r["inserted"]["file"] == f"/dev/fdset/{i}"
                    and f"/cle{i}/" in r["qdev"], "Origine du backend USB ou LUN")
            require(sum(t["fdset-id"] == i and any(x.get("opaque") == nom for x in t["fds"])
                        for t in sets) == 1, "Descripteur ambigu")
            port = q.call("qom-get", path=f"/machine/peripheral/cle{i}", property="port")
            require(str(port) == str(i), "Route du support")
            ports.append([int(port), r["qdev"]])
        require(len(block) == len(ports), "Inventaire des médias divergent")
        return dict(pci=[ctl[0][k] for k in ("bus", "slot", "function")], ports=ports)

    def ressources(self, q):
        board = b["state"](q)
        dev, = [d for bus in q.call("query-pci") for d in bus["devices"] if d.get("qdev_id") == "usb"]
        bar, = [r for r in dev["regions"] if r["bar"] == 0 and r["type"] == "memory"]
        key = "0000:%02x:%02x.%x" % tuple(dev[k] for k in ("bus", "slot", "function"))
        cmd = board["pci"][key]["cmd"]
        resultat = dict(bme=bool(cmd & 4), tes=[bool(u["gsts"] & (1 << 31)) for u in board["unites"].values()])
        if cmd & 2 and bar["address"] > 0:
            plage = (bar["address"], bar["address"] + bar["size"] - 1)
            def mot(off):
                return _register(q, plage, off, 4)
            op = mot(0) & 255
            require(32 <= op <= 256, "CAPLENGTH xHCI")
            resultat.update(run=bool(mot(op) & 1), halted=bool(mot(op + 4) & 1),
                            slots_configures=mot(op + 0x38) & 255)
        return resultat

    def noyau(self, q):
        self.protection["nova_start"] = self.ressources(q)

    def entree(self, q, d, entree):
        self.protection["efi"] = self.ressources(q)
        self.sata_entree = q.stats()
        peoff = struct.unpack_from("<I", self.pe, 60)[0] + 24
        rva = struct.unpack_from("<I", self.pe, peoff + 16)[0]
        taille = struct.unpack_from("<I", self.pe, peoff + 56)[0]
        dp = provenance(q, d, plages(q), entree - rva, taille)["peripherique"]
        types = [v[0] for v in dp]
        require(types in (["acpi", "pci", "usb", "partition"], ["acpi", "pci", "usb", "lun", "partition"])
                and dp[-1] == partition(self.supports[0]) and (len(dp) == 4 or dp[-2] == ["lun", 0]),
                "Chemin EFI ou partition système ambiguë")
        self.chemin = dict(pci=dp[1][1:], usb=dp[2][1:], esp_lba=dp[-1][2:4])

        self.q = q
        self.processus = q.proc
        self.liaison = self.association(q)
        require(self.chemin['pci'] == self.liaison['pci'][1:] and self.chemin['usb'] == [1, 0],
                'Port ou contrôleur EFI différent de QMP')
        stats = q.call("query-blockstats")
        boot = [r["stats"] for r in stats if r.get("device") == "media1"]
        require(len(boot) == 1 and boot[0]["rd_bytes"] > 0 and boot[0]["wr_bytes"] == 0,
                "Lecture de l'ESP par le backend amorcé")
        self.compteurs_usb = {r["device"]:r["stats"] for r in stats
                              if r.get("device", "").startswith("media")}

    def lire(self, d):
        require(b["gmem"](d, self.symboles["NOVA6C_SATURE"], 8) == bytes(8), "Journal saturé")
        raw = b["gmem"](d, self.symboles["NOVA6C_EVENEMENTS_V1"], 32 * 40)
        journal = []
        libre = False
        for typ, a, b1, c, e in struct.iter_unpack("<5Q", raw):
            if typ == 0:
                libre = True
            else:
                require(not libre and typ in (1, 2, 3), "Publication RAM incomplète")
                journal.append([typ, a, b1, c, e])
        return journal

    def prefixe(self, d):
        self.debut = self.lire(d)
        require([r[1] for r in self.debut if r[0] == 1] == [1, 2] and
                any(r[0] == 3 and r[1] > 0 for r in self.debut),
                "Préfixe à l'entrée réelle de l'ordonnanceur")
        if self.couper:
            require(self.association(self.q) == self.liaison, "Identité perdue avant interruption")
            self.sata_fin = self.q.stats()
            require(self.sata_entree == self.sata_fin, "E/S SATA avant interruption")
            raise ArretObserve()
        if self.incident:
            self.q.call("device_del", id="cle1")
            self.perdu = True
            if self.incident == "substitution":
                self.q.call("device_add", driver="usb-storage", id="remplacant", port="1",
                            bus="usb.0", drive="remplacement")


    def terminal(self, d, n, panne, phase, partis, sched, journal):
        self.evenements = self.lire(d)
        require(self.evenements[:len(self.debut)] == self.debut, "Préfixe RAM remplacé")
        jalons = [r[1] for r in self.evenements if r[0] == 1]
        require(jalons == [1, 2, 4, 0x205 if panne else 8 | n << 16, 16], "Jalons publiés")
        phases = [r for r in self.evenements if r[0] == 2]
        require(phases[-1][1:3] == [phase, n] and journal >> 16 == (5 if panne else 0),
                "Dernière étape ou refus discordant")
        require(phases[-1][3] & ~partis == 0 and phases[-1][4] & ~sched == 0,
                "Masques antérieurs contradictoires")

    def fin(self, q):
        self.protection["terminal"] = self.ressources(q)
        if self.perdu:
            peripheriques = [r["qdev"] for r in q.call("query-block") if r.get("qdev")]
            require(not any("/cle1/" in x for x in peripheriques), "Ancien média encore présent")
            if self.incident == "substitution":
                require(any("/remplacant/" in x for x in peripheriques), "Remplaçant absent")
                st = next(r["stats"] for r in q.call("query-blockstats") if r.get("device") == "remplacement")
                compteurs = {k: st[k] for k in ("rd_operations","wr_operations","flush_operations","unmap_operations")}
                require(not any(compteurs.values()), "Commande au remplaçant")
                self.autres_usb["remplacement"] = compteurs
            return
        require(self.association(q) == self.liaison, "Incarnation USB indéterminée")
        curr = {r["device"]:r["stats"] for r in q.call("query-blockstats")
                if r.get("device", "").startswith("media")}
        for dev, stats in curr.items():
            require(stats["wr_bytes"] == self.compteurs_usb[dev]["wr_bytes"] == 0,
                    "Écriture USB de l'invité")
            if dev != "media1":
                self.autres_usb[dev] = {k: stats[k] - self.compteurs_usb[dev][k]
                                         for k in ("rd_bytes","rd_operations","wr_operations","flush_operations","unmap_operations")}
                for champ in self.autres_usb[dev]:
                    require(stats[champ] == self.compteurs_usb[dev][champ], "Commande sur un autre média")
