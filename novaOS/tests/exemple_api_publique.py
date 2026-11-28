"""Compile l’exemple de la documentation contre le seul SDK distribué, sans réseau."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "nova-system-0.2.0"
ARCHIVE = ROOT / "distribution/sdk" / (PACKAGE + ".tar.gz")
EXAMPLE = ROOT / "novaOS/docs/api-publiques/fiches/process/self/exemple.rs"
TARGETS = {"aarch64-unknown-none-softfloat": 183, "x86_64-unknown-none": 62}


def main():
    checksum, name = ARCHIVE.with_suffix(".gz.sha256").read_text().split()
    if name != ARCHIVE.name or hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != checksum:
        raise ValueError("empreinte de l’archive SDK incorrecte")
    with tempfile.TemporaryDirectory(prefix="audit-api-exemple-", dir=os.environ["NOVAOS_TMPDIR"]) as tmp:
        work = Path(tmp)
        with tarfile.open(ARCHIVE, "r:gz") as archive:
            for member in archive:
                path = work / member.name
                if not member.isfile() or not path.resolve().is_relative_to(work / PACKAGE):
                    raise ValueError("membre SDK inattendu")
                path.parent.mkdir(exist_ok=True, parents=True)
                with archive.extractfile(member) as source, path.open("xb") as dest:
                    dest.write(source.read())
        lib = work / PACKAGE / "libs/nova-system/src/lib.rs"
        for target, machine in TARGETS.items():
            out = work / target
            out.mkdir()
            rustc = ["rustup", "run", "stable", "rustc", "--edition=2024", "--target", target,
                     "-Cpanic=abort", "-Cno-redzone=yes"]
            sdk = out / "libnova_system.rlib"
            subprocess.run([*rustc, "--crate-name", "nova_system", "--crate-type=rlib",
                            str(lib), "-o", str(sdk)], check=True, cwd=work)
            obj = out / "exemple.o"
            subprocess.run([*rustc, "--crate-type=lib", "--emit=obj", "--extern", f"nova_system={sdk}",
                            str(EXAMPLE), "-o", str(obj)], check=True, cwd=work)
            header = obj.read_bytes()[:20]
            if header[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", header, 16) != (1, machine):
                raise ValueError(f"objet ELF inattendu pour {target}")
            print(f"{target} : exemple vérifié, ELF64 ET_REL e_machine={machine}")


if __name__ == "__main__":
    main()
