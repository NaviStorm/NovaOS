"""Contrôler ou comparer des relevés documentaires externes. Python 3.11+."""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from controle_api_publiques import BASE, read_toml, require

CATALOGUE = BASE / "catalogue"


def records(path, fields=None):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        require("id" in header and len(header) == len(set(header)), f"{path.name}: colonnes")
        if fields is not None:
            require(header == fields, f"{path.name}: schéma différent")
        result = {}
        for row in reader:
            require(None not in row and all(v and v.strip() for v in row.values()),
                    f"{path.name}:{reader.line_num}: champ vide ou en trop")
            key = row["id"]
            require(key not in result, f"{path.name}:{reader.line_num}: doublon {key}")
            result[key] = row
    return result


def snapshot(path):
    schema = read_toml(CATALOGUE / "schema.toml")
    rows = records(path, schema["symbol_fields"])
    vocabulary = {"kind": "kinds", "mechanism": "mechanisms", "assessment": "assessments",
                  "implementation": "implementations", "qualification": "qualifications",
                  "lifecycle": "lifecycles", "authority": "authorities", "cost_model": "cost_models"}
    for key, row in rows.items():
        for field, table in vocabulary.items():
            require(row[field] in schema[table], f"{key}: {field}")
        link = urlsplit(row["reference"])
        require(link.scheme == "https" and link.hostname, f"{key}: référence")
        if row["assessment"] == "direct":
            require(row["mechanism"] == "alias" and row["native_ids"] != "-", f"{key}: alias")
        if row["implementation"] == "unimplemented":
            require(row["qualification"] == "not-run", f"{key}: qualification sans adaptateur")
    return rows


def validate_inventory():
    sources = records(CATALOGUE / "sources.csv")
    domains = records(CATALOGUE / "domaines.csv")
    native = records(BASE / "registre.csv")
    rows = snapshot(CATALOGUE / "entrees.csv")
    schema = read_toml(CATALOGUE / "schema.toml")
    for source in sources.values():
        require(source["origin"] in schema["origins"], f"{source['id']}: origine")
    for key, row in rows.items():
        require(row["source_id"] in sources and row["domain"] in domains, f"{key}: source ou domaine")
        ids = row["native_ids"].split()
        require(ids == ["-"] or all(i in native for i in ids), f"{key}: référence native")
    return {"sources": len(sources), "domains": len(domains), "symbols": len(rows)}


def compare(old, new):
    changes = []
    for key in sorted(old.keys() & new.keys()):
        fields = sorted(k for k in old[key] if old[key][k] != new[key][k])
        if fields:
            changes.append({"id": key, "fields": {k: [old[key][k], new[key][k]] for k in fields}})
    return {"added": sorted(new.keys() - old.keys()), "absent": sorted(old.keys() - new.keys()),
            "changed": changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshots", nargs="*", type=Path, metavar="CSV")
    args = parser.parse_args()
    if len(args.snapshots) not in (0, 2):
        parser.error("fournir zéro ou deux instantanés")
    try:
        if args.snapshots:
            result = compare(*(snapshot(path) for path in args.snapshots))
        else:
            result = validate_inventory()
            checker = Path(__file__).parent/"inventaire_externe"/"controle.py"
            subprocess.run([sys.executable,"-B",str(checker)],check=True)
            subprocess.run([sys.executable,"-B",str(checker.with_name("reference_api.py")),"verify"],check=True)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
