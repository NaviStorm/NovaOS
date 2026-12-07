"""Assembler les preuves achevées ; ne convertir aucune divergence en réussite."""
from paths import ROOT, BUILD
import hashlib,json,pathlib,subprocess,re
D=ROOT/'livraison-od-0240'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def latest(pattern):return sorted(BUILD.glob(pattern))[-1]
def proof(p):return dict(path=str(p.relative_to(BUILD)),sha256=sha(p))
binary=BUILD/'od-cargo/release/od';binary_hash=sha(binary)
rows=[];evidence=[]
for title,pattern,expected,failures in [
 ('Différentiel GNU','od-tests-*/results.json',1621,0),
 ('Options et locales','od-options-*/results.json',114,0),
 ('E/S générales','od-io-*/results.json',114,1),
 ('Descripteurs hérités','od-regressions-*/results.json',86,2),
 ('Lectures injectées','od-read-faults-*/results.json',3,0),
 ('Fermetures injectées','od-close-faults-*/results.json',6,0),
 ('SIGPIPE hérité','od-signals-*/results.json',3,0)]:
 p=latest(pattern);d=read(p);assert d['binary_sha256']==binary_hash
 count=len(d.get('tests',d.get('observations',[])));bad=d['failures'];bad=len(bad) if isinstance(bad,list)else bad
 assert (count,bad)==(expected,failures),(title,count,bad)
 if title=='E/S générales':
  failed=[i for i,t in enumerate(d['tests'])if not t['pass']];assert failed==[8]
 if title=='Descripteurs hérités':assert d['unexpected_failures']==0 and d['known_divergences']==2
 rows.append(dict(suite=title,platform='Darwin ARM64',executed=count,passed=count-bad,strict_failures=bad,proof=proof(p)))
 evidence.append(proof(p))
for suite in ('formats','pipes'):
 p=BUILD/'od-qemu-verification-final'/('verification-'+suite+'.json');d=read(p)
 assert len(d['profiles'])==4
 for q in d['profiles']:rows.append(dict(suite='QEMU '+suite,platform=q['architecture']+'/P9-'+str(q['sector']),executed=q['executed'],passed=q['passed'],strict_failures=q['failures'],proof=proof(p),distinct_boots=q['distinct_boots']))
 evidence.append(proof(p))
docs=sorted(BUILD.glob('docs-*'))[-1]
for p in sorted(docs.glob('*/*/result.json')):
 d=read(p);assert d['success'] and len(d['tests'])==9 and d['temporary_disk_removed']
 assert d['p9_before']==d['p9_after'] and sha(p.parent/'serial.log')==d['serial_sha256']
 assert d['manual_sha256']=={lang:sha(D/name)for lang,name in [('fr','man-od.md'),('en','man-od.en.md')]}
 rows.append(dict(suite='Documentation native',platform=d['arch']+'/P9-'+str(d['sector']),executed=9,passed=9,strict_failures=0,proof=proof(p)))
 evidence.append(proof(p))
assert sum(r['executed']for r in rows if r['suite']=='Documentation native')==36
main=sorted(BUILD.glob('od-main-*'))[-1]
assert read(main/'verification.json')['source_unchanged']
mainrows=[]
for p in sorted(main.glob('*/results.json')):
 d=read(p);assert d['success'] and not d['od_execution_qualified'] and d['source_patches']==[] and d['temporary_disks_removed']
 assert sha(p.parent/'serial.log')==d['serial_sha256'];mainrows.append(dict(architecture=d['architecture'],commit=d['main_commit'],executed=False,proof=proof(p)));evidence.append(proof(p))
assert {r['architecture']for r in mainrows}=={'aarch64','x86_64'}
bench=latest('od-benchmark-*/qualification.json').parent
qualification=read(bench/'qualification.json');assert qualification['environment_ok'] and qualification['all_ratios_pass']
assert read(bench/'conditions.json')['binary_sha256']==binary_hash
perf=read(bench/'results.json');assert len(perf)==10 and all(r['pass'] and r['ratio']<=1.10 for r in perf)
for name in ('qualification.json','conditions.json','results.json'):evidence.append(proof(bench/name))
identities=read(D/'identite-paquets.json')
for item in identities['packages']:
 assert sha(pathlib.Path(item['elf_path']))==item['elf_sha256'] and sha(pathlib.Path(item['packet_path']))==item['packet_sha256']
frozen=read(D/'noyau-gele.json');assert all(sha(ROOT/p)==h for p,h in frozen['sha256'].items())
report=dict(scope='OD Darwin et laboratoire natif qualifiés ; intégration ordinaire bloquée, lot IPC non approuvé',report_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),macho_sha256=binary_hash,native=identities,tests=rows,main=mainrows,performance=proof(bench/'results.json'),proofs=evidence)
(D/'qualification-finale.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
for lang in ('fr','en'):
 en=lang=='en';name='PERFORMANCES.en.md'if en else'PERFORMANCES.md'
 text=['# OD — macOS ARM64 performance'if en else'# OD — performances macOS ARM64','',f'SHA-256 Mach-O : `{binary_hash}`.',f'Preuve / evidence : `{bench}`.','',
 'Five alternating paired measurements after warm-up; exact outputs verified before timing. The 128-byte startup sample averages 50 direct launches. Raw CPU, RSS, throughput, timings and external activity are retained.'if en else'Cinq mesures appariées alternées après échauffement ; sorties exactes vérifiées avant chronométrage. Le démarrage sur 128 octets est la moyenne de 50 lancements directs par échantillon. CPU, RSS, débit, durées brutes et activité externe sont conservés.','',
 '| Taille / lignes | Traitement | Nova (s) | GNU (s) | Nova/GNU | ≤ 1,10 |','|---:|---|---:|---:|---:|---|']
 for r in perf:text.append(f"| {r['size']} / {r['output_lines']} | {' '.join(r['args'])}, {r['input_mode']} | {r['median']['Nova']:.9f} | {r['median']['GNU']:.9f} | {r['ratio']:.6f} | OK |")
 text+=['','| Traitement | Nova min / max / p95 (s) | GNU min / max / p95 (s) |','|---|---|---|']
 for r in perf:
  ds=[' / '.join(f"{r['dispersion'][n][k]:.9f}"for k in ('min','max','p95_nearest_rank'))for n in ('Nova','GNU')]
  text.append(f"| {r['size']} {' '.join(r['args'])} {r['input_mode']} | {ds[0]} | {ds[1]} |")
 text+=['','With five samples, nearest-rank p95 is the maximum, not a robust tail estimate. Historical failures 1.188 and 1.100497 remain preserved. Darwin timings measure neither QEMU nor the proposed IPC extension.'if en else'Avec cinq échantillons, p95 au rang supérieur est le maximum, sans estimation robuste de queue. Les dépassements historiques 1,188 et 1,100497 restent conservés. Ces temps Darwin ne mesurent ni QEMU, ni le coût de la proposition IPC.','']
 (D/name).write_text('\n'.join(text))
print(json.dumps(dict(suites=len(rows),macho=binary_hash,performance=len(perf),main=mainrows),indent=2))
lease_path=BUILD/'od-qemu-pipes-aarch64-1796668029729646000/aarch64-512/results.json'
lease=read(lease_path);assert not lease['success'] and lease['tests'][0]['status']==5 and not lease['tests'][0]['pass']
serial=lease_path.parent/'invite.serial';assert sha(serial)==lease['serial_sha256']
raw=serial.read_bytes();pid,=re.findall(rb'NXPIPE raccord pid=(\d+) role=2',raw)
assert re.search(rb'PROC pid='+pid+rb' .* sortie=0',raw)
assert b'NSHLIVE1'in raw and b'decision=68028 valide=0 echeance=67316 retour=5'in raw
report['laboratory_lease_counterexample']={'proof':proof(lease_path),'status':5,'od_process_status':0,'state':'échec conservé, bail expiré après douze ouvertures attestées'}
report['harness_failures']=[proof(BUILD/name)for name in ['od-qemu-pipes-aarch64-1796667510586753000/aarch64-512/results.json','od-qemu-pipes-single-aarch64-1796668323322660000/aarch64-512/results.json','od-main-1796663879140006000/aarch64/results.json']]

(D/'qualification-finale.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
for en in (False,True):
 name='QUALIFICATION.en.md'if en else'QUALIFICATION.md'
 labels={'Différentiel GNU':'GNU differential','Options et locales':'Options and locales','E/S générales':'General I/O','Descripteurs hérités':'Inherited descriptors','Lectures injectées':'Injected reads','Fermetures injectées':'Injected close errors','SIGPIPE hérité':'Inherited SIGPIPE','Documentation native':'Native documentation'}
 lines=['# OD — qualification report'if en else'# OD — rapport de qualification','',
 'The Darwin executable and historical native laboratory are qualified within the stated scope. Ordinary integration is blocked by signed admission/program resolution on main. The shared IPC proposal is not approved.'if en else'Le binaire Darwin et le laboratoire natif historique sont qualifiés dans le périmètre décrit. L’intégration ordinaire est bloquée par l’admission signée et la résolution des programmes dans main. La proposition IPC partagée n’est pas approuvée.','',
 f"Révision du relevé / report revision : `{report['report_commit']}`. Mach-O SHA-256 : `{binary_hash}`.",
 'Exact evidence hashes, source build records and native identities are linked in [qualification-finale.json](qualification-finale.json). Test results retain their original revision and local-source state; binary hashes determine reuse.'if en else'Les empreintes des preuves, les relevés de construction et les identités natives sont reliés dans [qualification-finale.json](qualification-finale.json). Les résultats gardent leur révision originale et l’état local des sources ; la réutilisation repose sur les empreintes des binaires.','',
 '| Suite | Platform | Executed | Passed | Strict mismatches |'if en else'| Suite | Plateforme | Exécutés | Réussis | Écarts stricts |','|---|---|---:|---:|---:|']
 for r in rows:lines.append(f"| {labels.get(r['suite'],r['suite'])if en else r['suite']} | {r['platform']} | {r['executed']} | {r['passed']} | {r['strict_failures']} |")
 lines+=['',
 'Each 110-case native format profile includes 109 GNU comparisons and one Nova version-identity check. AArch64/P9-4096 combines 106 cases before the requested pause with four cases on a new boot; the interrupted boot is not relabeled as normal shutdown. The other three format profiles record normal SMP shutdown. The seven extra pipe cases per profile use 216, 324 and 1296 bytes, crossing the 128-byte message boundary.'if en else'Chaque profil natif de 110 cas comprend 109 comparaisons GNU et un contrôle de l’identité de version Nova. AArch64/P9-4096 réunit 106 cas avant la pause demandée et quatre cas sur un nouveau démarrage ; le démarrage interrompu n’est pas reclassé en arrêt normal. Les trois autres profils de formats enregistrent l’arrêt SMP normal. Les sept cas de pipes supplémentaires par profil utilisent 216, 324 et 1 296 octets, au-delà de la frontière de 128 octets.','',
 'The three strict read-error mismatches remain failures, with independent Nova safety assertions passing. GNU 9.12 can print uninitialized data after a read error followed by a valid file. Its -S0/-N1 non-progress defect has a separate bounded witness. Neither behavior is reproduced. See [DIVERGENCE-LECTURE.en.md](DIVERGENCE-LECTURE.en.md).'if en else'Les trois écarts stricts après erreur de lecture restent des échecs de comparaison, avec assertions indépendantes de sûreté Nova réussies. GNU 9.12 peut afficher des données non initialisées après une erreur de lecture suivie d’un fichier valide. Son défaut de non-progression -S0/-N1 possède un témoin borné distinct. Aucun de ces comportements n’est reproduit. Voir [DIVERGENCE-LECTURE.md](DIVERGENCE-LECTURE.md).','',
 'The separate twelve-open laboratory workload remains a failure (shell status 5 after lease expiration, OD process status 0). The 1296-byte single-file workload keeps identical input bytes and unchanged rights, but does not qualify that twelve-open scenario. See [LIMITE-BAIL-LAB.en.md](LIMITE-BAIL-LAB.en.md).'if en else'Le scénario distinct de douze ouvertures reste en échec (statut shell 5 après expiration du bail, processus OD à 0). Le flux de 1 296 octets depuis un fichier unique garde les mêmes octets et droits, mais ne qualifie pas ce scénario à douze ouvertures. Voir [LIMITE-BAIL-LAB.md](LIMITE-BAIL-LAB.md).','',
 '## Exact main without the IPC proposal'if en else'## Main exact sans la proposition IPC','',
 'Both architectures boot the exact published main commit, with no source patch. The ordinary P9 file control succeeds. OD and its signed packet are present, but ordinary nsh does not resolve OD or /od: no OD ELF execution is claimed on main. This isolates an admission/routing dependency, not a dependency on partial pipe reads.'if en else'Les deux architectures démarrent le commit main publié exact, sans correctif des sources. Le témoin de lecture P9 ordinaire réussit. OD et son paquet signé sont présents, mais nsh ordinaire ne résout ni OD ni /od : aucune exécution de l’ELF OD sur main n’est revendiquée. Le blocage concerne l’admission et la route de lancement, et non la lecture partielle des pipes.','']
 for r in mainrows:lines.append(f"- `{r['architecture']}` : `{r['commit']}` ; `{r['proof']['path']}`.")
 lines+=['',
 'The current ELF uses historical IPC_RECEIVE and runs on the historical laboratory kernel without IPC_PIPE_READ. A persistent Ring 3 broker remains an architectural alternative; absolute necessity of a kernel extension has not been demonstrated. See [LOT-PARTAGE.en.md](LOT-PARTAGE.en.md), the [exact five-file kernel diff](diff-noyau-partage.patch) and the [40-file inventory](INVENTAIRE-PARTAGE.md).'if en else'L’ELF actuel utilise IPC_RECEIVE historique et s’exécute sur le noyau de laboratoire historique sans IPC_PIPE_READ. Un courtier Ring 3 persistant reste une autre solution architecturale ; la nécessité absolue d’une extension noyau n’est pas démontrée. Voir [LOT-PARTAGE.md](LOT-PARTAGE.md), le [diff exact des cinq fichiers noyau](diff-noyau-partage.patch) et l’[inventaire des 40 fichiers](INVENTAIRE-PARTAGE.md).','',
 '## Performance and remaining scope'if en else'## Performances et limites restantes','',
 'All ten Darwin workloads satisfy Nova/GNU <= 1.10 individually. [Raw-backed tables, dispersion and methodology](PERFORMANCES.en.md). No QEMU timing is compared with native GNU timing.'if en else'Les dix charges Darwin respectent individuellement Nova/GNU ≤ 1,10. [Tableaux issus des mesures brutes, dispersion et méthode](PERFORMANCES.md). Aucun temps QEMU n’est comparé au temps GNU natif.','',
 'Native limits remain explicit: 32 UTF-8 arguments/2560 bytes; ASCII classification; no locale/POSIX flag propagation by the historical launcher; historical whole-frame stdin consumption; no shared POSIX reader or SIGPIPE semantics; GNU macOS ARM64 numerical profile on both ISAs. Extended x86 long double is not emulated. See [PROFIL-NATIF.en.md](PROFIL-NATIF.en.md).'if en else'Les limites natives restent explicites : 32 arguments UTF-8/2 560 octets ; classification ASCII ; absence de transmission de locale et de POSIXLY_CORRECT par le lanceur historique ; consommation de stdin par trames entières ; absence de lecteur POSIX partagé et de signal SIGPIPE natif ; profil numérique GNU macOS ARM64 sur les deux ISA. Le long double étendu x86 n’est pas simulé. Voir [PROFIL-NATIF.md](PROFIL-NATIF.md).','',
 'Shared-system evidence is separate: 29 host checks, 18 IPC groups per architecture at 384 MiB and 4 GiB, and the 36 documentation consultations above with zero P9 writes. The memory checker preserves exact restoration and leak detection. The 16/32/64/128 GiB profiles, IPC before/after performance and physical boots are not qualified here. A8 remains closed. No main merge, Ethernet change, NovaAuth R2 work or Foundation migration is performed.'if en else'Les preuves du lot partagé sont distinctes : 29 contrôles hôte, 18 groupes IPC par architecture à 384 Mio et 4 Gio, et les 36 consultations documentaires ci-dessus avec zéro écriture P9. Le contrôle mémoire conserve la restitution exacte et la détection des fuites. Les profils 16/32/64/128 Gio, le coût IPC avant/après et les démarrages physiques ne sont pas qualifiés ici. A8 reste fermé. Aucune fusion main, modification Ethernet, reprise NovaAuth R2 ou migration Foundation n’est effectuée.','']
 (D/name).write_text('\n'.join(lines))
