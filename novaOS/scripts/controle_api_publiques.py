"""Valide le registre transversal et ses fiches. Python 3.11+, bibliothèque standard."""
import argparse
import calendar
import csv
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import sys
import tomllib
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "novaOS/docs/api-publiques"
RECORD_ID = re.compile(r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*")
TECHNICAL = {"id", "symbol", "signature", "selector", "since", "stability", "example"}
PROJECT_SOURCE = "https://github.com/NaviStorm/NovaOS/blob/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_toml(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


def local_file(root, relative):
    path = (root / relative).resolve()
    require(not Path(relative).is_absolute() and path.is_relative_to(root.resolve())
            and path.is_file(), f"référence locale invalide : {relative}")
    return path


@lru_cache
def check_evidence(source):
    if not urlsplit(source).scheme:
        local_file(ROOT, source)
        return
    require(source.startswith(PROJECT_SOURCE), f"provenance externe non prise en charge : {source}")
    rev, _, path = source.removeprefix(PROJECT_SOURCE).partition("/")
    require(re.fullmatch(r"[a-f0-9]{40}", rev) and re.fullmatch(r"[a-zA-Z0-9_./-]+", path)
            and ".." not in Path(path).parts and not Path(path).is_absolute(), f"objet Git non épinglé : {source}")
    obj = subprocess.run(["git", "cat-file", "-t", f"{rev}:{path}"], cwd=ROOT,
                         capture_output=True, text=True, check=False)
    require(obj.returncode == 0 and obj.stdout.strip() == "blob", f"preuve Git absente : {source}")


def check_card(row, schema, directory):
    cards = [read_toml(local_file(directory, lang + ".toml")) for lang in ("fr", "en")]
    for lang, card in zip(("fr", "en"), cards):
        require(set(card) == TECHNICAL | {"lang", "reference"}, f"{row['id']} métadonnées {lang}")
        require(card["id"] == row["id"] and card["lang"] == lang
                and card["stability"] == row["stability"], f"{row['id']} identité {lang}")
        require(all(isinstance(card[k], str) and card[k].strip() for k in TECHNICAL),
                f"{row['id']} métadonnée vide")
        require(set(card["reference"]) == set(schema["reference_fields"])
                and all(isinstance(v, str) and v.strip() for v in card["reference"].values()),
                f"{row['id']} rubriques {lang}")
        require(card["selector"] == "-" or card["selector"] in row["native_selectors"].split(),
                f"{row['id']} sélecteur de la fiche")
        local_file(directory, card["example"])
    require(all(cards[0][k] == cards[1][k] for k in TECHNICAL), f"{row['id']} divergence FR/EN")


def check_deprecation(row):
    if row["deprecation"] == "none":
        require(row["stability"] != "deprecated", f"{row['id']} annonce de dépréciation manquante")
        return
    require(row["stability"] == "deprecated", f"{row['id']} état de dépréciation incohérent")
    record = read_toml(local_file(BASE, row["deprecation"]))
    fields = {"id", "announced", "earliest_retirement", "version", "replacement",
              "migration_fr", "migration_en", "notice", "decision"}
    require(fields <= set(record) and record["id"] == row["id"], f"{row['id']} annonce incomplète")
    require(all(isinstance(record[k], str) and record[k].strip() for k in fields),
            f"{row['id']} champ de dépréciation vide")
    start, end = (date.fromisoformat(record[k]) for k in ("announced", "earliest_retirement"))
    last = calendar.monthrange(start.year + 2, start.month)[1]
    floor = start.replace(year=start.year + 2, day=min(start.day, last))
    require(end >= start, f"{row['id']} calendrier inversé")
    if end < floor:
        require(isinstance(record.get("moa_exception"), str) and record["moa_exception"].strip(),
                f"{row['id']} décision MOA requise pour moins de 24 mois")
        local_file(ROOT, record["moa_exception"])
    for key in ("migration_fr", "migration_en", "notice", "decision"):
        local_file(ROOT, record[key])


def validate(rows, schema, calls):
    require(schema["version"] == 1 and schema["architectures"] == ["x86_64", "aarch64"],
            "version ou architecture du schéma")
    ids, mapped, cards = set(), set(), set()
    enums = {"decision": "decisions", "implementation": "implementations",
             "docs_fr": "documentation", "docs_en": "documentation",
             "qualification": "qualifications", "stability": "stabilities", "rationale": "rationale"}
    for row in rows:
        require(set(row) == set(schema["fields"]) and all(isinstance(v, str) and v.strip() for v in row.values()),
                "colonne manquante, supplémentaire ou vide")
        rid = row["id"]
        require(RECORD_ID.fullmatch(rid) and rid.startswith(row["domain"] + ".") and rid not in ids,
                f"identifiant invalide ou double : {rid}")
        ids.add(rid)
        require(all(row[k] in schema[v] for k, v in enums.items()), f"{rid} valeur inconnue")
        require(row["mode"] in ("O", "C", "N", "OC", "ON", "CN", "OCN"), f"{rid} mode")
        isa = row["isa"].split("+")
        require(len(isa) == len(set(isa)) and set(isa) <= set(schema["architectures"]), f"{rid} ISA")
        check_evidence(row["evidence"])
        if rid == "process.sample":
            require(row["authority"] == "OBSERVE_SESSION" and row["native_selectors"] == "PROCESS_SAMPLE"
                    and row["mode"] == "O", "contrat historique d’observation de session")
        excluded = row["decision"] == "exclude"
        require(excluded == (row["implementation"] == "excluded") == (row["stability"] == "excluded")
                == (row["api"] == "none") == (row["target"] == "never"), f"{rid} exclusion")
        if excluded:
            require(row["authority"] == "denied" and row["abi"] == "none", f"{rid} autorité exclue")
        if row["implementation"] in {"proposed", "excluded"}:
            require(row["qualification"] == "not-run", f"{rid} qualification sans implémentation")
        if row["stability"] in {"stable", "deprecated"}:
            require(row["docs_fr"] == row["docs_en"] == "validated"
                    and row["qualification"] == "stable-both" and row["implementation"] == "delivered",
                    f"{rid} validation publique incomplète")
        if row["native_selectors"] != "-":
            for selector in row["native_selectors"].split():
                require(selector in calls and selector not in mapped, f"{rid} attribution de {selector}")
                mapped.add(selector)
        if {row["docs_fr"], row["docs_en"]} & {"paired-example", "validated"}:
            require(row["docs_fr"] == row["docs_en"], f"{rid} parité des fiches")
            check_card(row, schema, BASE / "fiches" / Path(*rid.split(".")))
            cards.add(rid)
        check_deprecation(row)
    require(mapped == set(calls), f"sélecteurs sans rattachement : {sorted(set(calls) - mapped)}")
    found = {p.parent.relative_to(BASE / "fiches").as_posix().replace("/", ".")
             for p in (BASE / "fiches").rglob("*.toml")}
    require(cards == found, "fiche orpheline ou absente")
    return len(mapped), len(cards)


def matrix(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["domain"]].append(row)
    title = ("# Matrice fonctionnelle · Functional coverage\n\n"
             "Chaque ligne du [registre](registre.csv) compte une seule fois par décision. "
             "O, C et N comptent les fonctions qui incluent observation, contrôle ou notification. "
             "Une fonction peut apparaître dans plusieurs de ces colonnes. / "
             "Each entry has one decision. O, C and N overlap when a function includes several operations.\n\n"
             "| Domaine / Domain | Total | O | C | N | Retenu / Retain | Report / Defer | Exclu / Exclude |\n"
             "|---|---:|---:|---:|---:|---:|---:|---:|")
    lines = [title]
    for name, items in [*sorted(groups.items()), ("**Total**", rows)]:
        kinds = Counter(char for item in items for char in item["mode"])
        decisions = Counter(item["decision"] for item in items)
        counts = [len(items), *(kinds[k] for k in "OCN"), *(decisions[k] for k in ("retain", "defer", "exclude"))]
        lines.append("| " + " | ".join([name, *map(str, counts)]) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", action="store_true", help="imprimer la matrice Markdown régénérée")
    args = parser.parse_args()
    schema = read_toml(BASE / "schema.toml")
    calls = read_toml(ROOT / "novaOS/abi/syscalls.toml")["call"]
    with (BASE / "registre.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == schema["fields"], "en-tête CSV différent du schéma")
        rows = list(reader)
    selectors, cards = validate(rows, schema, calls)
    output = matrix(rows)
    if args.matrix:
        print(output, end="")
    else:
        require(output == (BASE / "couverture.md").read_text(), "matrice à régénérer avec --matrix")
        print(f"{len(rows)} fonctions, {len(set(r['domain'] for r in rows))} domaines, "
              f"{selectors} sélecteurs, {cards} paire(s) de fiches FR/EN")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
