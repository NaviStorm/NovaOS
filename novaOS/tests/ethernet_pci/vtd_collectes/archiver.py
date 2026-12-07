"""Archive une liste fermée de témoins du banc. Aucun magasin, accord ou ZIP OEM."""
import argparse
import gzip
import io
from pathlib import Path
import tarfile
from preuves import CAS


def selection(root):
    yield root / "inactif/retrait.json", "ovmf/retrait.json"
    for cas in CAS:
        prefixe = "q35/" + cas + "/"
        yield root / "inactif" / (cas + "-controle.json"), prefixe + "controle.json"
        for nom in ("resultat.json", "ecran.ppm", "intel.pcap", "inconnu.pcap", "transactions.log",
                    "compteurs-qmp.jsonl"):
            yield root / "inactif" / cas / nom, prefixe + nom
    for cas, dossier in (("paquets", "paquets"), ("garde", "garde-tables")):
        for nom in ("82574.json", "pair.pcap", "pair-recu.bin", "pair-emis.bin", "rx.bin", "irq.bin",
                    "compteurs-qmp.jsonl", "interruptions.log"):
            yield root / dossier / nom, cas + "/" + nom
    for mode in ("xapic", "x2apic"):
        for message in ("msi", "msix"):
            for suffixe in ("", "-sid-refuse"):
                cas = mode + "-" + message + suffixe
                yield root / "irq" / cas / "resultat.json", f"irq/{cas}.json"
    for arch in ("aarch64", "x86_64"):
        for chemin, nom in (
            (f"rejeu-deux-arches/{arch}/resultat.txt", "rejeu"),
            (f"unitaires-{arch}.txt", "resolveur"),
            (f"courtier-tables/{arch}.txt", "courtier"),
            (f"hotes/{arch}/validation.txt", "pilotes"),
        ):
            yield root / chemin, f"hotes/{arch}-{nom}.txt"
    yield root / "arm-tables/resultat.json", "armvirt/comparaison.json"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("campagne", type=Path)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    with args.archive.open("xb") as f, gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0) as g:
        with tarfile.open(fileobj=g, mode="w") as archive:
            for source, nom in selection(args.campagne):
                contenu = source.read_bytes()
                if b"/Users/" in contenu or b"PRIVATE KEY-----" in contenu:
                    raise ValueError(f"Donnée privée potentielle dans {nom}")
                entete = tarfile.TarInfo(nom)
                entete.size = len(contenu)
                archive.addfile(entete, io.BytesIO(contenu))
