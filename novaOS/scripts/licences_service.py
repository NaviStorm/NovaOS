"""Embarque les notices des paquets verrouillés du service utilisateur dans l’ISO."""
import json
from pathlib import Path
import subprocess
import sys


def storage_source(components):
    # Keep the public MPL source offer tied to the exact imported tree.
    lock = json.loads((components / "novafs.lock.json").read_text())
    if lock["tree"] != "0abbc21df1c355a1b0fc1c17198bd59eab0a7587":
        raise ValueError("Mettre à jour et vérifier la source publique MPL de NovaFS")
    return ("Sources NovaFS (MPL-2.0) / NovaFS source code (MPL-2.0) — "
            "https://github.com/NaviStorm/NovaOS/tree/"
            "5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS\n")


def notices(target, destination, *, relais=False):
    root = Path(__file__).resolve().parents[1]
    manifest = root / "user" / "novafs" / "Cargo.toml"
    texts = {}
    components = root.parent / "components"
    source = storage_source(components)
    packages = {}
    projects = [(manifest, target), (components / "Cargo.toml", target)]
    if relais:
        projects.append((root / "boot/relais-bootid/Cargo.toml", "aarch64-unknown-uefi"))
    for project, platform in projects:
        data = subprocess.check_output([
            "rustup", "run", "stable", "cargo", "metadata", "--format-version", "1",
            "--manifest-path", project, "--filter-platform", platform, "--locked", "--offline",
        ], cwd=project.parent)
        for package in json.loads(data)["packages"]:
            packages[package["id"]] = package
    for package in packages.values():
        folder = Path(package["manifest_path"]).parent
        files = sorted(p for p in folder.iterdir() if p.is_file()
                       and p.name.upper().startswith(("LICENSE", "COPYRIGHT", "NOTICE")))
        if package["name"] in ("novaos-storage", "relais-bootid", "nova-system"):
            files.append(root / "LICENSE")
        if package["name"] == "r-efi":
            files.append(folder / "AUTHORS")  # Contient les notices amont complètes.
        if not files:
            raise ValueError(f"Licence introuvable pour {package['name']}")
        for p in files:
            name = f"{package['name']} {package['version']} — {p.name}"
            texts.setdefault(p.read_bytes(), []).append(name)
    with destination.open("wb") as out:
        out.write(source.encode())
        for content, packages in texts.items():
            out.write(("\n" + "\n".join(packages) + "\n\n").encode())
            out.write(content)


if __name__ == "__main__":
    notices(sys.argv[1], Path(sys.argv[2]), relais=sys.argv[1] == "aarch64-unknown-none-softfloat")
