"""Portes de livraison transversales. Les preuves qualifiées sont fournies hors ligne."""
import argparse
import calendar
import hashlib
import json
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

from collecte import BASE, ROOT, read_csv

FIRST = (0,30,0)
ARCHES = {"aarch64":183, "x86_64":62}
LEDGER = BASE/"cycles-natifs.json"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def release_number(value):
    need(isinstance(value,str) and re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)",value),
         f"version de livraison invalide : {value}")
    return tuple(map(int,value.split(".")))


def retirement_floor(announced):
    return announced.replace(year=announced.year+2,
                             day=min(announced.day,calendar.monthrange(announced.year+2,announced.month)[1]))


def check_dates(announcement, actual=None, planned=None, exception=False):
    start = date.fromisoformat(announcement)
    for label, value in (("planned",planned),("actual",actual)):
        if value:
            end = date.fromisoformat(value)
            need(end >= start and (exception or end >= retirement_floor(start)),
                 f"{label}: délai de dépréciation inférieur à 24 mois")


def proof(root, descriptor, *, binary=False):
    path = (root/descriptor["path"]).resolve()
    need(not Path(descriptor["path"]).is_absolute() and path.is_relative_to(root.resolve()),
         "chemin de preuve hors archive")
    need(path.is_file() and path.stat().st_size>0 and re.fullmatch("[0-9a-f]{64}",descriptor["sha256"]), "preuve absente")
    with path.open("rb") as stream:
        need(hashlib.file_digest(stream,"sha256").hexdigest() == descriptor["sha256"], "empreinte de preuve")
    return path if binary else json.loads(path.read_text(encoding="utf-8"))


def elf(root, descriptor, arch):
    path = proof(root,descriptor,binary=True)
    with path.open("rb") as stream:
        header = stream.read(64)
    need(len(header)==64 and header[:7]==b"\x7fELF\x02\x01\x01"
         and int.from_bytes(header[16:18],"little") in {2,3}
         and int.from_bytes(header[18:20],"little")==ARCHES[arch], "client ELF ou ISA incorrect")


def key(item):
    return (item["component"],item["arch"],item["contract"])


def unique(items, make_key):
    result = {}
    for item in items:
        identity = make_key(item)
        need(identity not in result, "identité dupliquée : "+str(identity))
        result[identity]=item
    return result


def inspect_release(root, entry):
    # These three independently produced manifests belong to the approved release dossier.
    # The packaging inventory specifies public versioned symbols/protocols per architecture.
    inventory = proof(root,entry["inventory"])
    extraction = proof(root,entry["contracts"])
    clients = proof(root,entry["clients"])
    for doc in (inventory,extraction,clients):
        need(doc["version"]==entry["version"], "provenance de livraison différente")
    scope = unique(inventory["surfaces"],key)
    contracts = unique(extraction["surfaces"],key)
    need(scope and {arch for _,arch,_ in scope} == set(ARCHES), "inventaire de livraison incomplet")
    need(scope.keys()==contracts.keys(), "écart entre paquet et contrats extraits")
    fingerprints = {}
    for ident,contract in contracts.items():
        need(all(isinstance(v,str) and v.strip() for v in ident) and ident[1] in ARCHES,"identité du contrat")
        # A versioned surface is retained even after removal from new source headers.
        # ABI facts include calling convention, layout, (export/opcode) identity and semantics.
        facts=contract["facets"]
        need(set(facts)=={"encoding","layout","calling","behavior","authority"} and
             all(isinstance(v,str) and v.strip() for v in facts.values()), "contrat binaire incomplet")
        fingerprints[ident]=facts
    witnesses=unique(clients["programs"],lambda r:(r["arch"],r["elf"]["sha256"]))
    covered=set()
    for program in witnesses.values():
        arch=program["arch"]
        need(arch in ARCHES and program["surfaces"], "client sans contrat")
        elf(root,program["elf"],arch)
        for surface in program["surfaces"]:
            covered.add((surface["component"],arch,surface["contract"]))
        need(isinstance(program["expected"],dict) and program["expected"], "oracle de comportement absent")
    need(covered==set(scope),"contrats sans ancien client ou client hors périmètre")
    images=entry["images"]
    need(set(images)==set(ARCHES),"images incomplètes")
    for descriptor in images.values():
        proof(root,descriptor,binary=True)
    return fingerprints,witnesses


def verify_replays(root, entry, previous, required_ids=None):
    current,witnesses=inspect_release(root,entry)
    if required_ids is not None:
        inventory=proof(root,entry["inventory"])
        attributed={(row["arch"],ident) for row in inventory["surfaces"] for ident in row.get("covers",[])}
        missing=required_ids-attributed
        need(not missing,"inventaire incomplet pour les API publiques du registre : "+str(sorted(missing)[:4]))
    # The initial qualified binaries also need a positive baseline on the release itself.
    expected={}
    for older,old_contracts,programs in [*previous,(entry["version"],current,witnesses)]:
        for ident,facts in old_contracts.items():
            need(current.get(ident)==facts, f"rupture du contrat historique {older} {ident}")
        for (arch,sha),program in programs.items():
            expected[(older,arch,sha)]=program
    observed={}
    for desc in entry["replays"]:
        report=proof(root,desc)
        ident=(report["baseline"],report["arch"],report["client_sha256"])
        need(ident in expected and ident not in observed,"rejeu étranger ou dupliqué")
        need(report["candidate"]==entry["version"] and
             report["image_sha256"]==entry["images"][report["arch"]]["sha256"], "mauvaise image de rejeu")
        need(report["observed"]==expected[ident]["expected"] and report["exit"]==0, "ancien client en échec")
        transcript=proof(root,report["transcript"])
        keys=("baseline","candidate","arch","client_sha256","image_sha256","observed","exit")
        need(all(transcript[k]==report[k] for k in keys),"trace de rejeu incohérente")
        observed[ident]=True
    need(expected.keys()==observed.keys(),"rejeux historiques manquants")
    return entry["version"],current,witnesses


def check_ledger(ledger, root, registry, target=None):
    need(ledger["schema"]==1,"schéma de politique")
    releases=ledger["releases"]
    ordered=[release_number(r["version"]) for r in releases]
    need(ordered==sorted(set(ordered)) and (not ordered or ordered[0]==FIRST),
         "première référence binaire ou ordre des versions incorrect")
    calendar_by_version={}
    for delivered in ledger.get("delivery_dates",[]):
        version=delivered["version"]
        release_number(version)
        date.fromisoformat(delivered["date"])
        need(version not in calendar_by_version,"double livraison datée")
        evidence=proof(root,delivered["evidence"])
        need(evidence["version"]==version and evidence["date"]==delivered["date"],
             "calendrier divergent de la décision publiée")
        calendar_by_version[version]=delivered["date"]
    for release in releases:
        v=release["version"]
        need(v not in calendar_by_version or calendar_by_version[v]==release["date"],"calendriers divergents")
        calendar_by_version[v]=release["date"]
    dates=[date.fromisoformat(r["date"]) for r in releases]
    need(dates==sorted(dates),"dates de livraison inversées")
    notices=unique(ledger["notices"],lambda n:n["id"])
    announced={r["id"]:r["deprecation"] for r in registry if r["deprecation"]!="none"}
    for ident,ref in announced.items():
        need(ident in notices and notices[ident]["notice"]==ref,"avis absent du cycle : "+ident)
    history=read_csv(BASE/"historique-natif.csv")
    historical_ids={r["id"].removeprefix("nova.") for r in history}
    current={r["id"]:r for r in registry}
    for row in history:
        if row["kind"]!="contract" or row["implementation"]!="delivered":
            continue
        ident=row["id"].removeprefix("nova.")
        if ident not in current or current[ident]["implementation"] not in {"delivered"}:
            need(notices.get(ident,{}).get("removed"),"retrait sans avis ni livraison : "+ident)
    known=set(current)|historical_ids|{r["id"].removeprefix("nova.") for r in read_csv(BASE/"sdk-nova.csv")}
    release_scopes={}
    for release in releases:
        register=proof(root,release["register"])
        need(register["version"]==release["version"],"registre de livraison divergent")
        identities=unique(register["interfaces"],lambda item:item["id"])
        scope={(arch,ident) for ident,item in identities.items() for arch in item["architectures"]}
        need(scope and all(ident and arch in ARCHES for arch,ident in scope),"portée native vide ou ISA inconnue")
        release_scopes[release["version"]]=scope
        known.update(identities)
    for ident,event in notices.items():
        need(ident in known, "identité de dépréciation non enregistrée : "+ident)
        path=(BASE.parent/event["notice"]).resolve()
        need(path.is_relative_to(BASE.parent) and path.is_file(),"avis public manquant")
        need(hashlib.sha256(path.read_bytes()).hexdigest()==event["notice_sha256"],"empreinte de l’annonce publique")
        notice=tomllib.loads(path.read_text())
        need(notice["id"]==ident and all(notice.get(k) for k in
             ("version","announced","earliest_retirement","replacement","migration_fr","migration_en","notice","decision")),
             "avis incomplet")
        for field in ("migration_fr","migration_en","notice","decision"):
            public=(ROOT/notice[field]).resolve()
            need(public.is_relative_to(ROOT) and public.is_file(),"justificatif manquant : "+field)
        exception=False
        if notice.get("moa_exception"):
            decision=(ROOT/notice["moa_exception"]).resolve()
            need(decision.is_relative_to(ROOT) and decision.is_file(),"décision MOA absente")
            exception=True
        removed=event.get("removed")
        removal_date=event.get("removed_date")
        need(bool(removed)==bool(removal_date),"retrait effectif sans version et date")
        planned=event.get("removal_planned")
        if planned:
            release_number(planned)
        if removed:
            release_number(removed)
            need(removed in calendar_by_version and calendar_by_version[removed]==removal_date,
                 "retrait sans livraison datée")
        check_dates(notice["announced"],removal_date,notice["earliest_retirement"],exception)
        if planned in calendar_by_version:
            check_dates(notice["announced"],planned=calendar_by_version[planned],exception=exception)
        if removal_date:
            need(removal_date >= notice["earliest_retirement"],"retrait avant la date promise")
    if target and release_number(target)>=FIRST:
        need(release_number(target) in ordered,"qualification binaire absente pour "+target)
    qualified=[]
    prior_scope=set()
    for release in releases:
        # A newer component must not be required of older releases. A versioned Git
        # register is retained in each approved dossier. Cross-check today's candidate
        # as well so a reduced packaging inventory cannot silently omit shipped APIs.
        required=release_scopes[release["version"]]
        for arch,ident in prior_scope-required:
            need(notices.get(ident,{}).get("removed")==release["version"],
                 f"retrait source sans annonce datée : {ident} {arch}")
        prior_scope=required
        if release["version"]==target:
            minimum={(arch,row["id"]) for row in registry if row["implementation"]=="delivered"
                     for arch in row["isa"].split("+")}
            need(minimum<=required,"API livrée absente du registre archivé")
        qualified.append(verify_replays(root,release,qualified,required))
    return len(notices),len(qualified)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--release",help="version dont l'admission est demandée")
    cli.add_argument("--artifacts",type=Path,default=ROOT)
    args=cli.parse_args()
    n,q=check_ledger(json.loads(LEDGER.read_text()),args.artifacts,
                     read_csv(BASE.parent/"registre.csv"),args.release)
    print(f"{n} avis de dépréciation, {q} livraisons binaires qualifiées depuis v0.30.0")


if __name__=="__main__":
    try:
        main()
    except (ValueError,KeyError,OSError) as error:
        sys.exit(str(error))
