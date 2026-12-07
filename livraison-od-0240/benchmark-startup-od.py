"""Démarrage : blocs appariés de lancements directs, sans exécutable time intermédiaire."""
from paths import BUILD, ARCHIVES, HISTORICAL
import hashlib,json,os,pathlib,statistics,subprocess,time,sys
from exclusive import exclusive
root=pathlib.Path(__file__).resolve().parent.parent
with exclusive('mesure précise du démarrage OD'):
 if os.getloadavg()[0]>max(2,(os.cpu_count() or 1)/2):sys.exit('Différé : charge externe trop élevée.')
 dest=BUILD/('od-benchmark-startup-'+str(time.time_ns()));dest.mkdir()
 data=dest/'input';data.write_bytes(bytes(range(128)))
 tools={'Nova':BUILD/'od-cargo/release/od','GNU':pathlib.Path('/opt/homebrew/bin/god')};env=dict(os.environ,LC_ALL='C')
 outputs=[subprocess.check_output([exe,'-tx1',data],env=env) for exe in tools.values()];assert outputs[0]==outputs[1]
 record={'method':'50 lancements directs par bloc, 5 paires alternées ; médiane par lancement','input_bytes':128,'output_sha256':hashlib.sha256(outputs[0]).hexdigest(),'binary_sha256':{n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in tools.items()},'load_before':os.getloadavg(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'samples':{'Nova':[],'GNU':[]}}
 def launch(exe):
  start=time.perf_counter();p=subprocess.Popen([exe,'-tx1',data],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  pid,status,usage=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status);stderr=p.stderr.read();assert p.returncode==0 and not stderr
  return {'wall':time.perf_counter()-start,'user':usage.ru_utime,'system':usage.ru_stime,'rss_bytes':usage.ru_maxrss}
 for exe in tools.values():
  for _ in range(5):launch(exe)
 for pair in range(5):
  for name in (['Nova','GNU'] if pair%2==0 else ['GNU','Nova']):
   raw=[launch(tools[name]) for _ in range(50)]
   record['samples'][name].append({'raw':raw,'mean_wall':statistics.mean(x['wall']for x in raw),'load_after':os.getloadavg()})
 record['median']={n:statistics.median(x['mean_wall']for x in rows) for n,rows in record['samples'].items()}
 record['ratio']=record['median']['Nova']/record['median']['GNU'];record['pass']=record['ratio']<=1.10
 record['dispersion']={n:{'min':min(x['mean_wall']for x in rows),'max':max(x['mean_wall']for x in rows),'p95_nearest_rank':max(x['mean_wall']for x in rows)}for n,rows in record['samples'].items()}
 (dest/'results.json').write_text(json.dumps(record,indent=2)+'\n');print(dest,record['median'],record['ratio'],record['pass'],flush=True)
 sys.exit(not record['pass'])
