#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read only. Verify historical examples, never sign or admit a package."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import tomllib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
CAT = "novaOS/libs/catalogue-pilotes/vecteurs/"
MAN = "novaOS/libs/gestionnaire-pilotes/vecteurs/"
PKG = "novaOS/tests/killer_e2400/paquet/"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def verify(root):
    lock = json.loads((HERE.parents[2] / "novadrivers.lock.json").read_bytes())
    rows = json.loads((HERE.parent / "consumers.json").read_bytes())["files"]
    expected = {p for p, r in rows.items() if r["next_review"] == "signed-package-or-public-vector"}
    seen, signatures = {}, []

    def data(name):
        p = root / name
        row = lock["files"][name]
        require(p.resolve(strict=True) == p and p.is_file(), name)
        require(("100755" if p.stat().st_mode & 0o111 else "100644") == row["mode"], name)
        b = p.read_bytes()
        seen[name] = sha256(b).hexdigest()
        require(seen[name] == row["sha256"], name)
        return b

    def signed(key, signature, message, name):
        pub = Ed25519PublicKey.from_public_bytes(data(key))
        pub.verify(signature, message)
        try:
            pub.verify(signature, bytes([message[0] ^ 1]) + message[1:])
        except InvalidSignature:
            signatures.append(dict(file=name, public_key=key, tamper="rejected"))
        else:
            raise ValueError(name)

    for folder, prefix in ((CAT, ""), (CAT, "dist-"), (PKG, "")):
        def document(stem, key, domain):
            name = folder + prefix + stem
            raw = data(name + ".toml")
            message = b"NovaOS/driver-" + domain + b"/v1\0" + struct.pack("<I", len(raw)) + raw
            signed(CAT + prefix + key + ".pub", data(name + ".sig"), message, name + ".toml")
            return tomllib.loads(raw.decode())

        m = document("pilote", "pilote", b"package")
        profile = document("profil", "systeme", b"resource")
        dep, = m["dependency"]
        payload = data(CAT + "profil.bin" if folder == CAT else "novaOS/user/killer-e2400/profil-cpu.toml")
        require(dep["required"] and dep["min"] <= profile["version"] < dep["before"]
                and all(dep[k] == profile[k] for k in ("id", "kind", "sha256"))
                and profile["sha256"] == sha256(payload).hexdigest()
                and profile["origin"] == m["origin"], folder)
        for image in m["image"]:
            machine = {"aarch64": 183, "x86_64": 62}[image["isa"]]
            name = folder + (prefix + image["isa"] if folder == CAT else "pilote") + ".pkg01"
            raw = data(name)
            n, = struct.unpack_from("<I", raw)
            header, sig, elf = raw[4:4+n], raw[4+n:68+n], raw[68+n:]
            member = image["member"].encode()
            expected_header = (b"NovaOS/ELF/pkg01" + bytes.fromhex(m["elf_package_id"])
                               + struct.pack("<IHHB", m["elf_package_revision"], machine, 1, len(member))
                               + member + struct.pack("<I", len(elf)) + sha256(elf).digest())
            require(sha256(raw).hexdigest() == image["package_sha256"]
                    and sha256(elf).hexdigest() == image["elf_sha256"]
                    and elf.startswith(b"\x7fELF\x02\x01") and struct.unpack_from("<H", elf, 18)[0] == machine
                    and header == expected_header, name)
            signed(CAT + prefix + "elf.pub", sig, header, name)

    for name, length, flags, fmt, fields, padding in (
            ("reserver", 64, 0, "<QQQI", (0, 17, 42, 3), 4),
            ("confirme", 88, 1, "<QQQ", (1, 8, 1), 32)):
        raw = data(MAN + name + ".data")
        require(len(raw) == length and struct.unpack_from("<HHHHQQQ", raw) ==
                (1, 11, length, flags, 0x0102030405060708, 13, 7)
                and struct.unpack_from(fmt, raw, 32) == fields and not any(raw[-padding:]), name)
    require(expected <= seen.keys() and len(expected) == 26 and len(signatures) == 11, "coverage")
    return dict(checked_sha256=seen, signatures=signatures, unsigned_data=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    print(json.dumps(verify(parser.parse_args().tree.resolve()), indent=2, sort_keys=True))
