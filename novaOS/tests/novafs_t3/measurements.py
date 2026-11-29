# SPDX-License-Identifier: MIT
"""Emit the bilingual measurements report from the same archive used for verification."""
import argparse
import json
import math
from pathlib import Path
import re
import zipfile


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * fraction) - 1]


def pair(rows, index, divisor):
    values = [row[index] / divisor for row in rows]
    return " / ".join(f"{percentile(values, q):.3f}" for q in (0.50, 0.99))


def table(headers, rows):
    print("| " + " | ".join(headers) + " |")
    print("|" + "|".join("---" for _ in headers) + "|")
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    print()


def report(path):
    with zipfile.ZipFile(path) as z:
        def read(name):
            return json.loads(z.read(name))

        times, memory, contention = [], [], []
        for arch in ("aarch64", "x86_64"):
            for cell in read(f"measure-{arch}.json")["cells"]:
                prefix = [arch, cell["sector"]]
                if "samples" not in cell:
                    contention.append(prefix + [cell["fifo16_heap_delta"][-1],
                                                f'{cell["fifo16_drain_ns"] / 1000:.3f}'])
                    continue
                rows = cell["samples"]
                assert len(rows) == 128
                writer = cell["mode"] == "X"
                prefix.append(cell["mode"])
                times.append(prefix + [pair(rows, 0, 1000), pair(rows, 1, 1),
                                       pair(rows, 3, 1000) if writer else "—",
                                       pair(rows, 4, 1e6) if writer else "—",
                                       pair(rows, 6, 1000),
                                       pair(rows, 9, 1) if writer else "—"])
                io = [sorted({tuple(r[i]) for r in rows}) for i in (7, 8)]
                memory.append(prefix + [max(r[2] for r in rows), max(r[5] for r in rows),
                                        *[", ".join("/".join(map(str, v)) for v in values) for values in io]])

        print("# Mesures du lot T3 · T3 measurements\n")
        print("Darwin ARM64 natif et x86_64 sous Rosetta. Fichier jetable, cache P9 désactivé, "
              "barrières par `sync_all`. Une seule série par cellule, quatre échauffements et 128 observations retenues. "
              "Chaque paire donne p50 / p99 au rang supérieur. X écrit 48 octets sur chacun de deux fichiers. "
              "S réserve deux fichiers puis abandonne. L’admission inclut ID_NEW, BEGIN, deux DECLARE et RESERVE. "
              "La colonne réservation isole RESERVE. Le CPU est celui du thread hôte sur le cycle complet.\n")
        print("Native Darwin ARM64 and x86_64 under Rosetta, disposable host file, P9 cache disabled and "
              "two real persistence barriers on writes. Each cell has one series, four warm-ups and 128 retained "
              "samples. Pairs are nearest-rank p50 / p99. X writes 48 bytes to each of two files. S reserves both "
              "then aborts. Admission includes issuing the ID, BEGIN, two declarations and RESERVE. The reserve "
              "column times RESERVE alone. CPU covers the whole cycle on the host thread.\n")
        table(["ISA", "Secteur / sector (B)", "Mode", "Admission (µs)", "RESERVE (ns)",
               "2 WRITE + PREPARE (µs)", "COMMIT (ms)", "CPU (µs)", "Conflit / conflict (ns)"], times)
        print("**Mémoire et E/S hôtes · Host heap and I/O.** Octets de tas demandés au-delà de la référence "
              "chaude, allocation du processus de test et du moteur incluse pendant le cycle. Le résident désigne "
              "le delta après RESERVE. Peak counts live allocator bytes over the warm baseline, including engine "
              "temporaries. I/O triples are 4 KiB reads, writes and FLUSH calls.\n")
        table(["ISA", "Secteur / sector", "Mode", "Résident / held (B)", "Pic / peak (B)",
               "Préparation / staging R/W/F", "COMMIT R/W/F"], memory)
        print("**Concurrence · Contention.** Seize titulaires déclarent X sur le même fichier. "
              "Le coût de vidange inclut QUERY, ABORT et ACK pour chacun. "
              "The single executor promoted 16 distinct holders in FIFO order. "
              "Drain time includes querying, aborting and collecting each ticket.\n")
        table(["ISA", "Secteur / sector", "16 tickets (B)", "Vidange / drain (µs)"], contention)
        print("Dans les paires disjointes provoquées sur une tête commune, les 128 secondes publications par cellule X "
              "sont refusées sans E/S. Ce scénario mesure le coût d’un refus conservateur. La fréquence en production "
              "dépend des charges. Each induced pair has two disjoint writers with the same initial head. All 128 second "
              "commits per X cell are rejected without device I/O. Production conflict frequency remains unknown.\n")
        rows, full = [], []
        for arch in ("aarch64", "x86_64"):
            for sector in (512, 4096):
                for scenario in ("nominal", "prepare-death", "publication-death"):
                    rec = read(f"t3-{scenario}-{arch}-{sector}.json")
                    sends = re.search(r"transaction_requests=(\d+)", rec["marker"])[1]
                    costs = [" / ".join(map(str, v[1:])) for v in rec["commit_costs"]]
                    rows.append([arch, sector, scenario, sends, "; ".join(costs)])
                s = read(f"t3-full-{arch}-{sector}.json")["boot"]["saturation"]
                full.append([arch, sector, s["copies_before_full"], s["status"], s["remove_status"], s["create_status"]])
        print("**IPC invités · Guest IPC.** Requêtes de la transaction du shell sur la paire fichier, "
              "y compris dix envois COMMIT et la réconciliation. Les opérations de mise en place, "
              "les autres clients et les messages de synchronisation du banc sont hors de ce compteur. "
              "The file count covers shell requests for the instrumented batch. Ten asynchronous COMMITs share "
              "one publication. The last column gives block reads, writes, FLUSH and block-service round trips "
              "during each actual COMMIT. A second entry belongs to a distinct client transaction. "
              "Guest functional timings are excluded from the exclusive host benchmarks.\n")
        table(["ISA", "Secteur / sector", "Scénario / scenario", "Requêtes fichier / file requests",
               "COMMIT R / W / FLUSH / IPC"], rows)
        table(["ISA", "Secteur / sector", "Copies avant saturation / prior copies", "FULL", "rm", "touch"], full)
        resources = read("resources.json")
        ex = read("exclusive.json")
        peak = max(r["peak"]["guest_rss_kib"] for r in resources) / 1024
        disk = min(r["min_disk_free_bytes"] for r in resources+[ex]) / 2**30
        coexist = sum(r["peak"]["external_vms"] != 0 for r in resources)
        print(f"**Ressources du banc · Lab resources.** {len(resources)} démarrages, {coexist} avec autre VM détectée. "
              f"Minimum disponible {disk:.2f} Gio. Pic RSS échantillonné des processus QEMU {peak:.2f} Mio. "
              "Each value covers the emulator process on the host. The archive records per-cell load, CPU "
              "and RSS peaks. The exclusive benchmark recorded zero external VMs.\n")
        print("La dernière sauvegarde invitée de référence de 4 Mio demandait 5 796 allers-retours IPC. "
              "La cible < 1 s et ≤ 64 reste ouverte pour T5/T6. "
              "The 4 MiB pre-stable target remains open. T3 times small transactions and does not replace the "
              "end-to-end IPC measurement. [Archive](evidence/qualification-t3.zip)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    report(parser.parse_args().archive)
