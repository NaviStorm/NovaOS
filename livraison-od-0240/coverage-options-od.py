"""Relier les options GNU examinées aux observations exactes, sans lancer de test."""
from paths import ROOT,BUILD
import hashlib,json
options_path=sorted(BUILD.glob('od-options-*/results.json'))[-1]
diff_path=sorted(BUILD.glob('od-tests-*/results.json'))[-1]
io_path=sorted(BUILD.glob('od-io-*/results.json'))[-1]
options=json.loads(options_path.read_text());diff=json.loads(diff_path.read_text());io=json.loads(io_path.read_text())
assert options['binary_sha256']==diff['binary_sha256']==io['binary_sha256']
assert not options['failures'] and not diff['failures']
rows=[]
def ids(args):return [r['id']for r in options['tests']if r['args']==args]
for i,opt in enumerate('aBbcDdeFfHhIiLlosOXx'):
    assert options['tests'][3*i]['args']==['-'+opt]
    rows.append(dict(option='-'+opt,positive=[3*i],combined=[3*i+1,60],negative=[3*i+2],negative_scope='option inconnue dans le groupe ; alias sans argument'))
values={'address-radix':('A','x'),'skip-bytes':('j','1'),'read-bytes':('N','17'),'format':('t','x1z'),'strings':('S','2'),'width':('w','24'),'endian':(None,'big')}
for name,(short,value) in values.items():
    row=dict(option=('-'+short+' / 'if short else '')+'--'+name,positive=ids(['--'+name+'='+value]),negative=ids(['--'+name+'=?']))
    assert row['positive'] and row['negative']
    row['separate_argument']=ids(['--'+name,value]);rows.append(row)
for name,positive in [('output-duplicates',['--output-duplicates','--format=x1','--width=16','--read-bytes=17']),('traditional',['--traditional','-An','-tx1','+1','+20'])]:
    rows.append(dict(option=('-v / 'if name=='output-duplicates'else '')+'--'+name,positive=ids(positive),negative=ids(['--'+name+'=1'])))
for name in ['help','version']:
    rows.append(dict(option='--'+name,positive_io=[i for i,r in enumerate(io['tests'])if ('doc_locale'in r if name=='help'else 'version_locale'in r)],negative=ids(['--'+name+'=1']),identity='NovaOS, texte original FR/EN ; aucune identité GNU revendiquée'))
# Les cas du différentiel de base portent des statuts et empreintes des deux sorties.
behaviors={
 'formats et tailles':lambda a:any(x.startswith('-t')for x in a),
 'endian':lambda a:any(x.startswith('--endian')for x in a),
 'largeur et alignement':lambda a:any(x.startswith('-w')or x.startswith('--width')for x in a),
 'sauts et limites':lambda a:any(x.startswith(('-j','-N','--skip-bytes','--read-bytes'))for x in a),
 'chaînes':lambda a:any(x.startswith(('-S','--strings'))for x in a),
 'adresses et étiquettes':lambda a:any(x.startswith('-A')or x=='--traditional'for x in a),
 'fin des options et stdin':lambda a:'--'in a or '-'in a,
 'répétitions':lambda a:'-v'in a or '--output-duplicates'in a,
}
links={name:dict(success=[r['id']for r in diff['observations']if predicate(r['args'])and r['gnu']['status']==0],error=[r['id']for r in diff['observations']if predicate(r['args'])and r['gnu']['status']!=0])for name,predicate in behaviors.items()}
report=dict(reference='GNU coreutils v9.12 c0f8514d989184921d9b12a4d103a7b23abc5af8, src/od.c et doc/coreutils.texi',binary_sha256=options['binary_sha256'],proofs={str(p.relative_to(BUILD)):hashlib.sha256(p.read_bytes()).hexdigest()for p in (options_path,diff_path,io_path)},options=rows,behaviors=links)
(ROOT/'livraison-od-0240/couverture-options.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
lines=['# OD — liaison explicite des options aux tests','','Les identifiants ci-dessous renvoient à `'+options_path.name+'` dans `'+options_path.parent.name+'`. Le manifeste [couverture-options.json](couverture-options.json) donne les SHA, le binaire, les cas détaillés et les liaisons aux 1 621 comparaisons de base. Les options viennent des sources et du manuel GNU examinés ; ce tableau relie leurs exigences aux observations. Une liste de cas n’est pas une preuve mathématique de tous les octets possibles.','','| Option | Cas positifs | Combinaisons | Cas négatifs |','|---|---|---|---|']
for row in rows:
    positive=str(row.get('positive',[])) if 'positive'in row else 'E/S '+str(row['positive_io'])
    lines.append('| `'+row['option']+'` | '+positive+' | '+str(row.get('combined',row.get('separate_argument',[])))+' | '+str(row['negative'])+' |')
lines+=['','Les alias sans argument sont testés seuls, cumulés et dans un groupe contenant une option inconnue. Les paramètres numériques ont aussi des cas de zéro, signe, suffixe, débordement et EOF dans le différentiel de base. Les options sans paramètre refusent `=1`. Les identités --help/--version et leurs langues sont contrôlées séparément des sorties GNU. Les erreurs E/S injectées et les divergences GNU documentées figurent dans les suites dédiées ; elles ne sont pas renommées en réussites.','']
(ROOT/'livraison-od-0240/COUVERTURE-OPTIONS.md').write_text('\n'.join(lines))
print(len(rows),'entrées options et',len(links),'familles reliées aux preuves')
