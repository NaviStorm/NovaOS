"""Inventaire de la branche OD face à la base publiée, sans modifier les sources."""
from paths import ROOT
import json,pathlib,re,subprocess,sys
base=sys.argv[1] if len(sys.argv)>1 else 'e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9'
shared=json.loads((ROOT/'livraison-od-0240/fichiers-lot-partage.json').read_text())
reasons={row['path']:row['reason'] for row in shared['files']}
reasons.update({
 'livraison-od-0240/.gitattributes':'Préserver les blancs de contexte du diff noyau exact ; aucun changement des contrôles du code source.',
 'components/od/src/args.rs':'Parseur indépendant GNU 9.12, opérandes historiques, diagnostics et précédences.',
 'components/od/src/docs.rs':'Aide et version originales FR/EN, identité réelle NovaOS et licence MIT.',
 'components/od/src/engine.rs':'Formats, adresses, alignements, endian et EOF partiels sans interface système.',
 'components/od/src/float.rs':'Conversion originale des formats IEEE demi/simple/double et bfloat16.',
 'components/od/src/guest.rs':'Adaptateur des fichiers et canaux autorisés de l’ABI native historique.',
 'components/od/src/host.rs':'Adaptateur Darwin des fichiers, stdin/stdout/stderr, locales et diagnostics.',
 'components/od/src/platform.rs':'Interfaces libSystem Darwin et conservation du contexte hérité.',
 'components/od/src/main.rs':'Sélection de l’adaptateur hôte ou natif selon la cible.',
 'components/od/Cargo.toml':'Paquet MIT OD isolé, dépendances locales natives conditionnelles.',
 'components/od/Cargo.lock':'Résolution reproductible des dépendances du portage.',
})
changed=set(subprocess.check_output(['git','diff','--name-only',base],cwd=ROOT,text=True).splitlines())
changed.update(subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines())
changed.add('livraison-od-0240/INVENTAIRE-BRANCHE.md')
lines=['# OD — inventaire complet de la branche', '', f'Base publiée comparée : `{base}`. Le lot partagé isolé possède son [inventaire détaillé](INVENTAIRE-PARTAGE.md) et son [diff noyau](diff-noyau-partage.patch). Ce tableau inclut également les fichiers du portage restauré et les notices de licence.', '', '| Chemin complet | Objet ou fonctions | Justification |', '|---|---|---|']
for name in sorted(changed):
 p=ROOT/name
 assert name.startswith(('components/od/','livraison-od-0240/')) or name in reasons,('Périmètre non recensé',name)
 reason=reasons.get(name)
 if reason is None:
  if '/notices/' in name:reason='Conservation de la notice et des droits de la dépendance correspondante ; aucune modification du code tiers.'
  elif p.suffix in ('.md','.1'):reason='Documentation, résultats, conditions de reprise ou manuel OD publiable.'
  elif p.suffix in ('.json','.sha256'):reason='Inventaire, provenance, empreintes ou résultats reproductibles OD.'
  elif p.suffix=='.patch':reason='Diff exact demandé pour la revue MOE ; aucune application automatique.'
  elif '/lab/' in name:reason='Provisionnement de fixtures fictives OD via les bibliothèques existantes, sans droit nouveau.'
  elif p.suffix=='.bin':reason='Corpus binaire fictif et déterministe du laboratoire OD.'
  else:reason='Construction, qualification ou archivage reproductible OD ; aucun composant système installé.'
 if p.exists() and p.suffix in ('.rs','.py','.c'):
  source=p.read_text();names=list(dict.fromkeys(re.findall(r'\b(?:fn|def)\s+(\w+)\s*(?:[<(])',source)))
  functions=', '.join(names) if names else p.name
 else:functions=p.name
 lines.append('| `'+str(p)+'` | '+functions.replace('|','\\|')+' | '+reason+' |')
lines += ['', f'{len(changed)} fichiers recensés. Les fichiers de notices sont listés individuellement pour rendre le périmètre exhaustif. Aucun fichier hors de ce tableau n’est inclus volontairement dans le delta de livraison.']
(ROOT/'livraison-od-0240/INVENTAIRE-BRANCHE.md').write_text('\n'.join(lines)+'\n')
print(len(changed),'fichiers recensés contre',base)
