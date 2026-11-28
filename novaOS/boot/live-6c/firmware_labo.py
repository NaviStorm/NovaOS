"""Construit une variante BDS 5Q sur copie. Conserve le vérificateur de reçus 5Q."""
import argparse
from pathlib import Path
import subprocess

BOOT = Path(__file__).resolve().parents[1]
BDS = Path("OvmfPkg/Library/PlatformBootManagerLib/NovaBootPio.c")


def construire(source, dossier):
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
    (copie/BDS).write_text(texte)
    subprocess.run(["bash", BOOT/"diagnostic-5j/compiler-edk.sh"], cwd=copie, check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("edk5q", type=Path)
    p.add_argument("sortie", type=Path)
    a = p.parse_args()
    construire(a.edk5q, a.sortie.resolve())
