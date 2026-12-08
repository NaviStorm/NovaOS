"""Vue documentaire dérivée des observations versionnées, sans accès réseau."""
import csv
import hashlib
import json
import re
import tarfile
import tomllib
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from collecte import BASE, ROOT, read_csv
from historique import NETWORK_EDITIONS, records, timeline_events
from natif import REVISIONS
from reference_labels import TEXT, TERMS


def translated(value, lang):
    return value[lang == "en"] if isinstance(value, (tuple, list)) else value


def indexed(path, key):
    return {r[key]: r for r in read_csv(path)}


def order(row):
    provider = row["provider"]
    if provider == "novaos":
        revision = (*REVISIONS, *NETWORK_EDITIONS).index(row["edition"])
    else:
        revision = 0
    pieces = tuple((0, int(x)) if x.isdigit() else (1, x)
                   for x in re.findall(r"\d+|\D+", row["edition"]))
    return (provider != "seed", provider, revision, pieces, row["module"], row["architecture"])


def call_parts(declaration, start):
    """Only split at the closing parenthesis paired with the known argument opener."""
    depth = 0
    for i in range(start, len(declaration)):
        c = declaration[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if not depth:
                return declaration[start + 1:i], declaration[i + 1:].strip()
    return None


def declared_io(row, name):
    decl, provider, kind = (row[k] for k in ("declaration", "provider", "kind"))
    if provider == "node" and kind == "method" and decl.startswith("["):
        forms = json.loads(decl)
        args, returns = [], []
        for form in forms:
            for types in form["types"]:
                values = [": ".join(filter(None, p)) for p in types["params"]]
                if values:
                    args.append(form["form"] + "\n" + ", ".join(values))
                elif "()" in form["form"]:
                    args.append(form["form"])
                if types["return"]:
                    returns.append(form["form"] + " → " + types["return"])
        return ("\n".join(dict.fromkeys(f["form"] for f in forms)),
                "\n".join(dict.fromkeys(args)), "\n".join(dict.fromkeys(returns)))
    if kind == "operator":
        slots = dict(re.findall(r"(?:^| )(Inputs|Outputs)\((.*?)\)(?= (?:Outputs|Type Constraints|Attributes)\(|$)", decl))
        return decl, slots.get("Inputs"), slots.get("Outputs")
    if kind not in ("fn", "function", "method", "syscall"):
        return decl, None, None
    if provider in ("winmd", "apple-sdk") or kind == "syscall":
        start = decl.find("(")
    elif provider in ("nova-sdk", "windows"):
        token = re.search(r"\bfn\s+\w+(?:<[^()]*>)?\s*(?=\()", decl)
        start = token.end() if token else -1
    else:
        # Complex C declarators and overload sets keep the original full declaration.
        symbol = name.split("::")[-1].split(".")[-1]
        token = re.search(r"(?<![\w])" + re.escape(symbol) + r"\s*(?=\()", decl)
        start = token.end() if token else -1
    if provider == "apple-sdk" and start >= 0 and re.match(r"\(\s*\*", decl[start:]):
        return decl, None, None
    if start < 0 or (parts := call_parts(decl, start)) is None:
        return decl, None, None
    args, tail = parts
    if tail.startswith("->"):
        result = tail[2:].strip().rstrip(";")
    elif provider == "apple-sdk":
        result = decl[:start].strip() if not tail or tail.startswith("__attribute__") else None
    elif provider in ("linux", "posix", "opencl", "vulkan", "seed") and tail in ("", ";"):
        prefix = decl[:start].strip()
        result = prefix[:-len(symbol)].strip() if prefix.endswith(symbol) else None
        if result and any(c in result for c in "();"):
            result = None
    else:
        result = None
    return decl, args or TEXT["noargs"], result


def library(row):
    p, scope = row["provider"], row["availability"]
    if p == "windows":
        spec = json.loads(row["limits"]) if row["limits"].startswith("{") else {}
        return " / ".join(dict.fromkeys(filter(None, (spec.get("dll"), spec.get("lib"))))) or (
            scope.split("; ")[-1] if scope.lower().endswith(".dll") else None)
    if p == "apple-sdk":
        return scope.partition("literal TAPI targets: ")[2].strip() or None
    if p == "apple":
        match = re.search(r"/documentation/([^/#?]+)/", row["reference"])
        return match[1] if match else None
    if p == "node" and row["module"]:
        return "node:" + row["module"]
    return {"nova-sdk":"nova-system", "glibc":"libc.so.6", "qt":"Qt Widgets",
            "opencl":"OpenCL", "vulkan":"Vulkan", "onnx":"ai.onnx", "onnx-opset":"ai.onnx"}.get(p)


def sheets():
    pairs = {}
    for path in sorted((BASE.parent / "fiches").rglob("fr.toml")):
        docs = [tomllib.loads(path.with_name(lang + ".toml").read_text()) for lang in ("fr", "en")]
        first, second = docs
        if any(first[k] != second[k] for k in ("id", "symbol", "signature", "example")):
            raise ValueError("fiches divergentes " + str(path))
        ref = {k: (first["reference"][k], second["reference"][k]) for k in first["reference"]}
        if ref.keys() != second["reference"].keys():
            raise ValueError("champs bilingues divergents")
        ref["description"] = ref.pop("function")
        example = (path.parent / first["example"]).resolve()
        if not example.is_relative_to(path.parent.resolve()):
            raise ValueError("exemple hors fiche")
        ref.update(symbol=first["symbol"], example=example.read_text().strip(), since=(first["since"], second["since"]))
        pairs["nova." + first["id"]] = dict(ref, declaration=first["signature"])
        if first["symbol"].startswith("nova_system::"):
            pairs["nova.sdk.rust." + first["symbol"].removeprefix("nova_system::")] = ref
    return pairs


def examples():
    result = defaultdict(dict)
    proof = json.loads((BASE / "temoins.json").read_text())
    for test in proof["results"]:
        path = BASE / "temoins" / test["source"]
        if path.parent.resolve() != (BASE / "temoins").resolve():
            raise ValueError("chemin de témoin invalide")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != test["sha256"]:
            raise ValueError("témoin modifié " + path.name)
        for imp in test["direct"]:
            result[imp["id"]][path.name] = data.decode().strip()
    return {i:"\n\n".join(name + "\n" + text for name, text in sorted(s.items())) for i,s in result.items()}


def released_examples():
    """Lire le fichier régulier de l’exemple désigné par la distribution."""
    manifest = json.loads((ROOT / "distribution/manifests/novaos-0.20.0-sdk.json").read_text())["sdk"]
    path = (ROOT / manifest["archive"]).resolve()
    if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"]:
        raise ValueError("archive du SDK non conforme")
    entry = f'nova-system-{manifest["version"]}/examples/threads/main.rs'
    with tarfile.open(path) as archive:
        member = archive.getmember(entry)
        if not member.isfile() or member.size > 1024 * 1024:
            raise ValueError("exemple non régulier")
        data = archive.extractfile(member).read()
    return "exemples/" + entry, data, manifest["sha256"] + ":" + manifest["archive"]


def sdk_calls(source):
    """Retenir les appels qualifiés par un module explicitement importé du SDK."""
    code = re.sub(r"//[^\n]*", "", source)
    imported = set()
    for group in re.findall(r"use nova_system::\{([^{}]+)\};", code):
        imported.update(name.strip() for name in group.split(","))
    return {"nova.sdk.rust." + mod + "::" + fn
            for mod, fn in re.findall(r"\b(\w+)::(\w+)(?:::[<]\w+[>])?\s*\(", code)
            if mod in imported}


def snapshot(row, name, profiles, seed, register):
    omit = {"id", "provider", "semantic_profile", "native_ids", "domain", "declaration"}
    view = {k:v for k,v in row.items() if k not in omit and v}
    for k in ("status", "assessment", "implementation", "qualification", "platform", "kind", "lifecycle"):
        if k in view:
            view[k] = TERMS.get(view[k], view[k])
    view["library"] = library(row)
    p = row["provider"]
    if p == "novaos" and row["kind"] == "contract":
        view["component"] = row["module"]
    elif p == "winmd":
        view["component"] = row["availability"] or row["edition_axis"]
    elif p == "seed":
        view["component"] = row["module"]
    else:
        view["component"] = {
            "novaos": "NovaOS", "nova-sdk": "nova-system", "node": "Node.js",
            "qt": "Qt Widgets", "onnx": "ONNX", "onnx-opset": "ONNX",
            "opencl": "OpenCL", "vulkan": "Vulkan", "linux": "Linux", "glibc": "glibc",
            "windows": "Win32", "apple": view["library"] or "Apple DocC",
        }.get(p, row["edition_axis"])
    kind = row["kind"]
    decl, args, result = declared_io(row, name)
    if kind in ("abi-export", "message", "contract") or decl.startswith("deprecated operator;"):
        view["notation"] = decl
    else:
        view["declaration"] = decl
    view.update(parameters=args, returns=result)
    if kind == "syscall":
        behavior = json.loads(row["limits"])
        view.update(errors=", ".join(behavior["errors"]) or TEXT["noerrors"],
                    returns=behavior["return"], authority=behavior["rights"])
        extra = {k:v for k,v in behavior.items() if k not in ("errors", "return", "rights") and v}
        view["limits"] = json.dumps(extra, ensure_ascii=False, indent=2) if extra else None
    if row["provider"] == "vulkan" and kind == "function":
        codes = [s for s in re.split("[,;]",row["limits"]) if s.startswith("VK_ERROR_")]
        if codes:
            view["errors"] = ", ".join(codes)
    if row["provider"] == "node" and row["limits"] == "[]":
        view.pop("limits", None)
    if row["native_ids"] and row["native_ids"] != "-":
        view["native_ids"] = " ".join("nova." + n for n in row["native_ids"].split())
    if profile := profiles.get(row["semantic_profile"]):
        view["difference"] = (profile["difference_fr"], profile["difference_en"])
    if row["provider"] == "seed":
        view["difference"] = (seed["contract_fr"], seed["contract_en"])
        view.pop("limits", None)
    if kind == "contract" and register:
        view["description"] = (register["fr"], register["en"])
    if urlsplit(view["reference"]).scheme != "https":
        raise ValueError("référence non HTTPS " + row["id"])
    return {k:v for k,v in view.items() if v}


# These rows were checked against this public snapshot. The small pin list lets
# standalone readers verify them without fetching Git history or copying the CSV.
REGISTRY_REVISION = "accf28479ba381577ac6ab9e572b28e95fdbc26c"
REGISTRY_URL = ("https://github.com/NaviStorm/NovaOS/blob/" + REGISTRY_REVISION
                + "/novaOS/docs/api-publiques/registre.csv")


def registry_links(path, pins):
    lines = path.read_bytes().splitlines(keepends=True)
    reader = csv.reader(line.decode("utf-8") for line in lines)
    column = next(reader).index("id")
    found = {}
    previous = reader.line_num
    for fields in reader:
        ident = fields[column]
        if ident in found:
            raise ValueError("identifiant ambigu du registre " + ident)
        found[ident] = reader.line_num if reader.line_num == previous + 1 else None
        previous = reader.line_num
    links = {}
    for pin in pins:
        ident = pin["id"]
        key = "nova." + ident
        line = found.get(ident)
        if (not re.fullmatch(r"[a-z0-9._-]+", ident) or key in links
                or line != int(pin["line"]) or not line
                or hashlib.sha256(lines[line - 1]).hexdigest() != pin["sha256"]):
            raise ValueError("ligne du registre absente, ambiguë ou modifiée " + ident)
        links[key] = f"{REGISTRY_URL}#L{line}"
    return links


def resolve_links(view, cards, registry):
    """Only an explicitly pinned native mapping may point outside the card set."""
    external = {}
    for key in ("native_ids", "replacement"):
        for ident in view.get(key, "").split():
            pinned = key == "native_ids" and view["edition"] in NETWORK_EDITIONS and ident in registry
            # Exactly one destination must exist. Replacements always require a card.
            if (ident in cards) == pinned:
                raise ValueError("cible absente ou ambiguë " + ident)
            if pinned:
                external[ident] = registry[ident]
    if external:
        view["registry_links"] = external


def catalogue():
    registry = registry_links(BASE.parent / "registre.csv", read_csv(Path(__file__).with_name("reference_registry.csv")))
    profiles = indexed(BASE / "rapprochements.csv", "profile")
    seeds = indexed(BASE / "entrees.csv", "id")
    register = indexed(BASE.parent / "registre.csv", "id")
    domains = indexed(BASE / "domaines.csv", "id")
    documentation, witnesses = sheets(), examples()
    sample_name, sample, sample_evidence = released_examples()
    calls = sdk_calls(sample.decode())
    groups = defaultdict(list)
    for row in records():
        groups[row["id"]].append(row)
    events = defaultdict(list)
    for e in timeline_events():
        if e["id"] not in groups:
            raise ValueError("événement orphelin " + e["id"])
        events[e["id"]].append(e)
    cards = {}
    for ident, rows in sorted(groups.items()):
        seed = seeds.get(ident, {})
        name = seed.get("symbol") or ident.partition(".")[2]
        if ident.startswith("nova.sdk.rust."):
            name = ident.removeprefix("nova.sdk.rust.")
        elif ident.startswith(("nova.sys.", "nova.ipc.")):
            name = ident.rsplit(".", 1)[1]
        sheet = documentation.get(ident, {})
        snapshots = []
        for r in sorted(rows, key=order, reverse=True):
            view = snapshot(r, name, profiles, seed, register.get(ident.removeprefix("nova.")))
            domain = domains.get(r["domain"])
            view["domain"] = (domain["fr"], domain["en"]) if domain else r["domain"]
            # Keep the wire/registry notation when a reviewed sheet supplies the public wrapper.
            if sheet:
                view.update(sheet)
            if ident in calls and r["evidence"] == sample_evidence:
                view["example_source"] = sample_name
            if ident in witnesses:
                view.setdefault("example", witnesses[ident])
            resolve_links(view, groups, registry)
            snapshots.append(view)
        cards[ident] = dict(name=name, native=any(r["provider"] in ("novaos","nova-sdk") for r in rows),
                            rows=snapshots, events=events[ident])
    return cards
