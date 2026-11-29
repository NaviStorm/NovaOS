"""Construit une variante BDS 5Q sur copie. Conserve le vérificateur de reçus 5Q."""
import argparse
from pathlib import Path
import subprocess

BOOT = Path(__file__).resolve().parents[1]
BDS = Path("OvmfPkg/Library/PlatformBootManagerLib/NovaBootPio.c")


def construire(source, dossier, options_5q=False, remise_native=False):
    dossier.mkdir(mode=0o700)
    copie = dossier / "edk"
    copie.mkdir()
    subprocess.run(["rsync", "-a", "--exclude=/Build", "--exclude=/Conf", "--exclude=.git",
                    "--exclude=__pycache__", str(source.resolve())+"/", str(copie)+"/"], check=True)
    historique = (BOOT/"diagnostic-5q/Chargeur5Q.c").read_bytes()
    if (copie/BDS).read_bytes() != historique:
        raise ValueError("BDS différent de la référence 5Q")
    texte = historique.decode()
    # Conserver le handle issu de l'énumération du RID et du port. La signature
    # vérifiée après LoadImage couvre toujours le PE et l'ESP lus via BlockIO.
    texte = texte.replace("    Block = Candidate;", "    Disk = Handles[I];\n    Block = Candidate;")
    a = texte.index("  S = gBS->LocateProtocol(&gEfiRamDiskProtocolGuid")
    z = texte.index("  File = FileDevicePath(Disk", a)
    texte = texte[:a] + texte[z:]
    texte = texte.replace("EFI_DEVICE_PATH_PROTOCOL *Path, *Tail,", "EFI_DEVICE_PATH_PROTOCOL *Path,")
    texte = texte.replace("  EFI_RAM_DISK_PROTOCOL *Ram;\n", "")
    recherche = "  S = gBS->LoadImage(FALSE, gImageHandle, File, NULL, 0, &Image);"
    assert texte.count(recherche) == 1
    texte = texte.replace(recherche,
        "  if (B[14] >= Bytes || B[15] < 512 || B[15] > Bytes - B[14]) {\n"
        "    return EFI_SECURITY_VIOLATION;\n  }\n"
        "  S = gBS->LoadImage(FALSE, gImageHandle, File, Buffer + B[14], B[15], &Image);")
    texte = texte.replace("  B[24] = (UINTN)Loaded->ImageBase;",
        "  if (Loaded->DeviceHandle != Disk) {\n    return EFI_SECURITY_VIOLATION;\n  }\n"
        "  B[24] = (UINTN)Loaded->ImageBase;")
    if not options_5q:
        # Le reçu est vérifié par le BDS avant StartImage. L'ancre d'affichage
        # appartient au seul diagnostic 5Q. STANDARD exige zéro option externe.
        a = texte.index("  /* L'ancre doit")
        z = texte.index("  B[27] = 3;", a)
        texte = texte[:a] + """  if (Loaded->LoadOptionsSize != 0 || Loaded->LoadOptions != NULL) {
    return EFI_SECURITY_VIOLATION;
  }
""" + texte[z:]
    (copie/BDS).write_text(texte)
    if remise_native:
        pilote = copie / "MdeModulePkg/Bus/Pci/XhciDxe"
        xhci = (pilote / "Xhci.c").read_text()
        debut = xhci.index("\nXhcExitBootService (")
        fin = xhci.index("\n}", debut)
        handler = xhci[debut:fin]
        for old, new in [
            ("  Xhc   =", "  EFI_STATUS Halt, Restore;\n\n  Xhc   ="),
            ("  XhcHaltHC (", "  Halt = XhcHaltHC ("),
            ("  PciIo->Attributes (", "  Restore = PciIo->Attributes (")
        ]:
            assert handler.count(old) == 1
            handler = handler.replace(old, new)
        handler += "\n  NovaRemise6C (Xhc, Halt, Restore);"
        xhci = (xhci[:debut]+handler+xhci[fin:]).replace(
            '#include "Xhci.h"', '#include "Xhci.h"\nVOID NovaRemise6C(USB_XHCI_INSTANCE*, EFI_STATUS, EFI_STATUS);')
        (pilote / "Xhci.c").write_text(xhci)
        with (pilote / "XhciSched.c").open("a") as f:
            f.write("\n"+(BOOT/"live-6c/remise_xhci.h").read_text())
    subprocess.run(["bash", BOOT/"diagnostic-5j/compiler-edk.sh"], cwd=copie, check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("edk5q", type=Path)
    p.add_argument("sortie", type=Path)
    p.add_argument("--options-5q", action="store_true", help="témoin du refus IMAGE par STANDARD")
    p.add_argument("--remise-native", action="store_true", help="publier la clôture xHCI sur ExitBootServices")
    a = p.parse_args()
    if a.remise_native and a.options_5q:
        p.error("deux interfaces de transfert exclusives")
    construire(a.edk5q, a.sortie.resolve(), a.options_5q, a.remise_native)
