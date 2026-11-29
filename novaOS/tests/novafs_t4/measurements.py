# SPDX-License-Identifier: MIT
"""Render bilingual nearest-rank recovery metrics from archived raw samples."""
from argparse import ArgumentParser
from math import ceil
import json
from pathlib import Path
from zipfile import ZipFile
from evidence import ARCHES, need


def rank(values, fraction):
    return sorted(values)[ceil(len(values)*fraction)-1]


def render(archive):
    print("""# Coût de la récupération locale · Local recovery costs

Sur un créneau exclusif, le banc ouvre en lecture seule un fichier ordinaire de 384 blocs de 4 Kio (1,5 Mio). Chaque cellule comporte quatre échauffements exclus puis 128 observations. Les percentiles utilisent le rang supérieur. Le temps mur et le temps CPU du thread couvrent le montage ou le parcours complet des deux graphes, y compris la destruction des structures temporaires. L’ouverture du fichier et la construction du périphérique sont hors chronométrage. Le tas mesure le maximum temporaire au-dessus du niveau initial de l’allocateur instrumenté. Les lectures sont des appels au périphérique de 4 Kio. Le cache de fichiers Darwin est chaud. Toute écriture ou FLUSH fait échouer le test.

Exclusive host slot, ordinary read-only file, 384 × 4 KiB blocks (1.5 MiB). Four excluded warmups and 128 observations per cell. Percentiles use nearest rank. Wall and thread CPU time cover mount or the full two-graph check, including temporary destruction. File open and device construction are outside the timer. Heap reports peak additional live bytes from the instrumented allocator. Reads count 4 KiB block requests. The Darwin file cache is warm. Any write or FLUSH fails the test.

| Hôte / Host | Secteur B | Vue / View | Opération | Mur p50 µs | Mur p95 µs | Mur p99 µs | CPU p50 µs | CPU p99 µs | Tas max B | Lectures max |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|""")
    with ZipFile(archive) as z:
        ex=json.loads(z.read("exclusive-monitor.json"))
        need(ex["official_timing"] and ex["mode"]=="exclusive" and not ex["errors"],"exclusive slot not verified")
        for isa in ARCHES:
            costs=json.loads(z.read("host/"+isa+"/costs.json"))
            for cell in costs["cells"]:
                wall,cpu,heap,reads=zip(*cell["samples"])
                need(len(wall)==128,"missing samples")
                measures=[rank(wall,q)/1000 for q in (0.5,0.95,0.99)]+[rank(cpu,q)/1000 for q in (0.5,0.99)]
                fields=[isa,str(cell["sector"]),cell["view"],cell["operation"]]+[f"{v:.2f}" for v in measures]
                print("| "+" | ".join(fields+[str(max(heap)),str(max(reads))])+" |")
    print("""
Les profils couvrent deux secteurs, trois images et deux opérations sur deux ISA, soit 3 072 mesures. Le montage de l’échantillon déchiré refuse dès la première lecture. Le contrôleur indépendant lit encore le graphe exploitable pour produire son rapport. L’horloge du thread est calibrée sous charge et pendant une pause. Darwin ARM64 utilise clock_gettime_nsec_np, Rosetta x86_64 utilise Mach THREAD_BASIC_INFO. Les échantillons, calibrages et compteurs de ressources figurent dans l’archive. Ces temps décrivent les copies du banc, hors délai de redémarrage, IPC et matériel physique.

Across both ISAs, two sector sizes, three images and two operations give 3,072 measured samples. Mount rejects this torn-anchor fixture on its first read. The independent checker continues inspecting the readable graph for diagnostics. Thread clocks are calibrated under load and across sleep. Native ARM64 uses clock_gettime_nsec_np, Rosetta uses Mach THREAD_BASIC_INFO. The archive contains every sample, clock calibration and resource monitor. These timings describe the host fixtures and exclude guest reboot, IPC and physical devices.

[Archive des mesures / Raw samples](evidence/qualification-t4.zip) · [Méthode / Method](../../../../novaOS/tests/novafs_t4/measure.py) · [Reproduction](reproduction.md)""")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    render(p.parse_args().archive)
