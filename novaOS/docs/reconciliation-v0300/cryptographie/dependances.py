# SPDX-License-Identifier: MIT
"""Lecture hors ligne des verrous Git et métadonnées des archives Cargo vérifiées.
Offline inventory of Git lockfiles and verified Cargo package metadata.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tomllib

OS = Path(__file__).resolve().parents[4]
CACHE = Path(os.environ.get("CARGO_HOME", Path.home()/".cargo"))/"registry/cache"
FAMILLES = set("""ed25519-dalek curve25519-dalek ed25519 signature x25519-dalek
embedded-tls aes aes-gcm p256 ecdsa sha2 hmac hkdf argon2 blake2 chacha20poly1305
hpke der spki const-oid pkcs8 chacha20 poly1305 ghash polyval aead cipher ctr
digest elliptic-curve crypto-bigint fiat-crypto ctutils cmov rand_chacha
zeroize subtle getrandom rand_core""".split())


def licence(nom, empreinte):
    for p in sorted(CACHE.glob(f"*/{nom}.crate")):
        if hashlib.sha256(p.read_bytes()).hexdigest() != empreinte:
            continue
        with tarfile.open(p) as archive:
            m = archive.extractfile(nom+"/Cargo.toml")
            return tomllib.loads(m.read().decode())["package"].get("license")
    return None


def inventaire():
    verrous = subprocess.check_output(["git", "ls-files", "*Cargo.lock"], cwd=OS, text=True).splitlines()
    packages = {}
    for chemin in sorted(verrous):
        for p in tomllib.loads((OS/chemin).read_text())["package"]:
            if p["name"] not in FAMILLES:
                continue
            k = (p["name"], p["version"], p["checksum"])
            packages.setdefault(k, []).append(chemin)
    return {"lockfiles": len(verrous), "packages": [
        dict(name=n, version=v, sha256=h, license=licence(n+"-"+v, h), locks=packages[n,v,h])
        for n,v,h in sorted(packages)
    ]}


if __name__ == "__main__":
    print(json.dumps(inventaire(), indent=2, sort_keys=True))
