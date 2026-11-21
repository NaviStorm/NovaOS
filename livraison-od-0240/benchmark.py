"""Mesures appariées OD, verrou inter-chantiers, aucun résultat GNU simulé."""
import json,os,pathlib,statistics,subprocess,sys,time
root=pathlib.Path(sys.argv[1]);lock=root.parent/'.qualification-utilitaires-exclusive.lock'
try:lock.mkdir()
except FileExistsError:sys.exit('Différé : verrou de qualification occupé.')
owner=f'OD {os.getpid()}'
try:
 (lock/'owner').write_text(owner)
 if os.getloadavg()[0]>max(2,(os.cpu_count() or 1)/2):sys.exit('Différé : charge externe trop élevée.')
 dest=root/'build/od-benchmark';dest.mkdir(parents=True,exist_ok=True)
 results=[];env=dict(os.environ,LC_ALL='C');tools={'Nova':root/'build/od-cargo/release/od','GNU':pathlib.Path('/opt/homebrew/bin/god')}
 for size,args in [(128,['-t','x1']),(1048576,['-t','x1']),(1048576,['-t','fD']),(1048576,['-v','-t','o2'])]:
  data=dest/f'input-{size}';data.write_bytes((bytes(range(256))*(size//256+1))[:size])
  for name,exe in tools.items():
   with (dest/(name+'.output')).open('wb') as out:subprocess.run([str(exe),*args,str(data)],stdout=out,env=env,check=True)
  if (dest/'Nova.output').read_bytes()!=(dest/'GNU.output').read_bytes():raise RuntimeError('Sorties différentes : mesure interdite')
  samples={'Nova':[],'GNU':[]}
  for i in range(5):
   for name in (['Nova','GNU'] if i%2==0 else ['GNU','Nova']):
    log=dest/f'{size}-{args[-1]}-{i}-{name}.time';start=time.perf_counter()
    with log.open('wb') as err:subprocess.run(['/usr/bin/time','-l',str(tools[name]),*args,str(data)],stdout=subprocess.DEVNULL,stderr=err,env=env,check=True)
    wall=time.perf_counter()-start;samples[name].append({'wall':wall,'bytes':size,'bytes_per_second':size/wall,'resource_log':str(log)})
  med={k:statistics.median(x['wall'] for x in v) for k,v in samples.items()};ratio=med['Nova']/med['GNU'];results.append({'size':size,'args':args,'samples':samples,'median':med,'ratio':ratio,'pass':ratio<=1.10})
  print(size,args,med,ratio,'OK' if ratio<=1.10 else 'ÉCHEC',flush=True)
 (dest/'results.json').write_text(json.dumps(results,indent=2)+'\n')
finally:
 if (lock/'owner').read_text()==owner:(lock/'owner').unlink();lock.rmdir()
