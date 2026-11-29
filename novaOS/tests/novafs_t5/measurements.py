# SPDX-License-Identifier: MIT
"""Render the bilingual tables from a successful, independently replayed archive."""
import argparse
import json
from pathlib import Path
from statistics import median

ARCH = {"aarch64":"ArmVirt", "x86_64":"Q35"}

def render(result):
    out = []
    emit = out.append
    emit("# T5 · Mesures / Measurements")
    emit("""
La référence historique est la sauvegarde dans un nom libre, après insertion de `X` au début d’un document de 4 194 304 octets. Le document source et les 4 194 305 octets du résultat sont relus hors invité. La durée murale additionne transfert avant confirmation et publication jusqu’au retour, en excluant l’attente de l’opérateur. Les originaux 6F indiquaient 1 032,936 ms sur Q35 et 1 169,859 ms sur ArmVirt. La comparaison ci-dessous utilise le même scénario sur la base T4 et sur T5.

The historical vi save inserts one byte at the beginning of an existing 4 MiB document and saves it under a free name. The stopped image supplies both exact file contents. Wall time includes the actual transfer and confirmed publication on either side of the operator prompt. Five independent exclusive boots of each build per cell were interleaved in alternating order. The UTF-8 fixture contains 128-byte ASCII lines. Compression, frequently edited binary content and other edit patterns require their own measurements. The observed extrema describe this sample. Population tail latency is unqualified.

| Machine | Secteur / sector (B) | T4 médiane / median (ms) | T5 médiane / median (ms) | T5 min–max (ms) | T5 Mio/s · MiB/s | Objectifs / passes |
|---|---:|---:|---:|---:|---:|---:|""")
    saves=result["saves"]
    for old,new in zip(saves[::2],saves[1::2]):
        assert old["build"]=="base" and new["build"]=="t5" and (old["arch"],old["sector"])==(new["arch"],new["sector"])
        emit(f'| {ARCH[new["arch"]]} | {new["sector"]} | {old["median_ms"]:.3f} | {new["median_ms"]:.3f} | {new["min_ms"]:.3f}–{new["max_ms"]:.3f} | {new["median_MiB_s"]:.3f} | {new["passed"]}/{new["boots"]} |')
    selection = result["series_selection"]
    if selection["excluded"]:
        emit("\nLe cycle initial de huit démarrages est conservé hors statistiques. Un contrôle local d’archive chevauchait le début du cycle. La décision d’exclure le cycle entier a été enregistrée avant les séries suivantes. Les statistiques utilisent les cycles 2 à 6. / The entire first eight-boot cycle is preserved outside the official statistics because an archive scan overlapped its start. The replacement cycle was specified before subsequent results were available.")
    emit("""
## Frontières et charge / Boundaries and traffic

| Sauvegarde seule / save only | T4 | T5 |
|---|---:|---:|""")
    def limits(version, selector):
        vals=[x for r in saves if r["build"]==version for x in selector(r)]
        lo,hi=min(vals),max(vals)
        return str(lo) if lo==hi else f"{lo}–{hi}"
    for key,label in (("editor_shell","vi ↔ nsh"),("shell_fs","nsh ↔ NovaFS"),("fs_block","NovaFS ↔ relais"),("block_driver","Relais ↔ pilote bloc")):
        pick=lambda r: (v[key] for v in r["rounds_per_boot"])
        emit(f'| {label} | {limits("base",pick)} | {limits("t5",pick)} |')
    for key,label in (("synchronous","Total synchrone / synchronous"),("with_gifts","Transferts de capacités acquittés compris / including acknowledged grants")):
        emit(f'| {label} | {limits("base",lambda r:r[key])} | {limits("t5",lambda r:r[key])} |')
    for key,label in (("read","Pilote → périphérique · lectures / device reads"),("write","Écritures / writes"),("flush","Barrières / flush completions")):
        pick=lambda r: (v[key] for v in r["device_per_boot"])
        emit(f'| {label} | {limits("base",pick)} | {limits("t5",pick)} |')
    for idx,label in enumerate(("PUT réussis / successful", "TAKE réussis / successful", "Reprises PUT / put retries", "Reprises TAKE / take retries")):
        a=limits("base",lambda r:(m[idx] for m in r["mailbox"])); b=limits("t5",lambda r:(m[idx] for m in r["mailbox"]))
        if idx>=2: a="non instrumenté / unmeasured"
        emit(f"| {label} | {a} | {b} |")
    emit("| Dépôts asynchrones / asynchronous deposits | "+limits("base",lambda r:r["asynchronous_deposits"])+" | "+limits("t5",lambda r:r["asynchronous_deposits"])+" |")
    emit("""
Les plages de compteurs ci-dessus conservent les variations par démarrage. Chaque différence de lecture est rapprochée des deux échanges de contrôle correspondants dans la même trace. / Counter ranges include observed boot-to-boot variation. The oracle reconciles each device operation with the actual messages on its two lower boundaries.

Les cinq contrôles de groupe T5 portent sur 1 024 lectures et 1 047 écritures. Chaque page utilise la boîte de 4 Kio et atteint le portail du pilote. Les reprises de boîte, les attentes de crédit et les opérations physiques sont donc essentielles à l’interprétation du seuil IPC. Les 64 échanges comprennent deux dons acquittés. Une paire de PUT/TAKE complète le transfert d’une page dans un seul sens. Le relais compte ses propres requêtes/réponses.

Five grouped controls cover 1,024 reads and 1,047 writes. The driver still validates and completes each device operation. The 64 figure counts synchronous control requests and two acknowledged capability transfers. The separate mailbox counters expose successful one-way page transfers and failed attempts before the slot became available. Counting every kernel entry or cross-process dependency gives a larger number.

## Transaction explicite / Explicit transaction

| Machine | Secteur (B) | Client ↔ NovaFS | NovaFS ↔ relais | WRITE_FROM | PREPARE | COMMIT | Autres / other | Lectures, écritures, FLUSH / device pages and barriers |
|---|---:|---:|---:|---:|---:|---:|---:|---|""")
    for r in result["explicit_costs"]:
        rd,wr,f,total=r["io"]; transfer,prep,commit,other=r["block_phases"]
        emit(f'| {ARCH[r["arch"]]} | {r["sector"]} | {r["application_rounds"]} | {total} | {transfer} | {prep} | {commit} | {other} | {rd}, {wr}, {f} |')
    emit("""
La sonde suit un seul titulaire et ticket, de ID_NEW à la première réponse COMMITTED, y compris la répétition de WRITE_FROM. L’ouverture des handles, HELLO, le second COMMIT et la consultation du reçu se trouvent hors de cette fenêtre. Une première implémentation mesurée dépensait 1 048 échanges NovaFS/relais, dont 1 040 pour WRITE_FROM. Elle lisait la source une page à la fois. Le changement suivant regroupe les lectures d’une source encore identique à la génération publiée. Les deux FLUSH subsistent. Les contrôles détaillés relais/pilote de la sauvegarde vi ont leur propre sonde.

A separate service probe attributes work to the same ticket from ID_NEW through the first confirmed commit, including the duplicate WRITE_FROM. Opening handles, negotiation and later receipt reconciliation are outside this window. The intermediate ungrouped source incurred 1,048 block-service round trips, including 1,040 in WRITE_FROM. A private change to the source keeps transaction-local read semantics. The full lower actor matrix was instrumented on the vi workload.

## Mémoire et CPU / Heap and CPU

| Hôte Darwin / host | Secteur (B) | Tas de préparation, pic / incremental peak (B) | Plan retenu / retained (B) | Préparation mur / CPU (ms) | Publication mur / CPU (ms) |
|---|---:|---:|---:|---:|---:|""")
    for a,host in result["host"].items():
        for s in (512,4096):
            rows=[r for r in host["heap"] if r["sector"]==s]
            med=lambda k: median(r[k] for r in rows)
            emit(f'| {a} | {s} | {int(med("heap_peak_increment_bytes"))} | {int(med("heap_retained_increment_bytes"))} | {med("prepare_ns")/1e6:.3f} / {med("prepare_cpu_ns")/1e6:.3f} | {med("publish_ns")/1e6:.3f} / {med("publish_cpu_ns")/1e6:.3f} |')
    emit("""
Médianes de cinq processus par hôte et géométrie, sur fichier synthétique. Le compteur porte sur le tas supplémentaire du moteur pendant la préparation. Le tampon de 4 Mio fourni par l’application est déjà alloué au départ. Le cas hôte précrée les deux fichiers et utilise 1 025 pages de données et 20 pages de métadonnées. La fixture qui crée également un nom pendant le lot mesure 21 pages de métadonnées. Sur le service invité, la copie depuis un fichier publié emploie aussi une fenêtre réutilisable d’au plus 2 Mio et ses deux listes de références. Les plans d’autres transactions peuvent être évincés sous contrôle de l’autorité. L’éditeur du banc rapporte 352, 416 et 480 Kio aux trois points de sa télémétrie.

Host heap increments exclude the caller-owned input, fixture and file cache already present before preparation. CPU values measure the host thread. The 1,025 data pages include the second file. Metadata cost depends on whether its name already exists. The guest source-copy window can add up to 2 MiB plus its reference lists to the retained destination plan. Emulator RSS and CPU below are peak host process samples over the whole boot. They include firmware, kernel and other actors.

| Machine | Secteur (B) | RSS QEMU T4 / T5 (Kio) | Pic CPU hôte T4 / T5 (%) |
|---|---:|---:|---:|""")
    for old,new in zip(saves[::2],saves[1::2]):
        emit(f'| {ARCH[new["arch"]]} | {new["sector"]} | {old["guest_peak_rss_kib"]} / {new["guest_peak_rss_kib"]} | {old["guest_peak_host_cpu_percent"]:.1f} / {new["guest_peak_host_cpu_percent"]:.1f} |')
    emit("""
## Commande cp par clavier USB / Existing HID cp

| Machine | Secteur (B) | Temps / time (ms) | Mio/s · MiB/s | Lectures / reads | Écritures / writes | FLUSH |
|---|---:|---:|---:|---:|---:|---:|""")
    for r in result["hid_copy"]:
        d=r["device_delta"]
        emit(f'| {ARCH[r["arch"]]} | {r["sector"]} | {r["elapsed_ms"]:.3f} | {r["logical_MiB_s"]:.4f} | {d["rd_operations"]} | {d["wr_operations"]} | {d["flush_operations"]} |')
    emit("""
Une observation exclusive par cellule. Cette commande garde le protocole historique de copie et son coût. Le seuil de sauvegarde de vi et la transaction multifichier portent sur d’autres parcours. / One exclusive boot per cell for HID cp. It still uses its historical command path. Its timings are reported independently from the editor save and the explicit transaction.
""")
    return "\n".join(out)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("summary",type=Path)
    args=p.parse_args()
    print(render(json.loads(args.summary.read_bytes())).rstrip())
