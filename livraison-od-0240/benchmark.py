"""Mesures appariées OD, verrou inter-chantiers, aucun résultat GNU simulé."""
from paths import BUILD, ARCHIVES, HISTORICAL
import json,os,pathlib,statistics,subprocess,sys,time,re,random,hashlib
root=pathlib.Path(sys.argv[1]);lock=root.parent/'.qualification-utilitaires-exclusive.lock'
from exclusive import exclusive
def external_workers():
 lines=subprocess.check_output(['ps','-axo','pid=,pcpu=,comm='],text=True,env=dict(os.environ,LC_ALL='C')).splitlines()
 found=[]
 for line in lines:
  fields=line.split(None,2)
  if len(fields)!=3:continue
  name=pathlib.Path(fields[2]).name
  if name.startswith('qemu-system-') or name in ['rustc','cargo','clang','clang++','ld']:
   found.append({'pid':int(fields[0]),'cpu_percent':float(fields[1]),'program':name})
 return found
with exclusive('benchmark macOS'):
 if os.getloadavg()[0]>max(2,(os.cpu_count() or 1)/2):sys.exit('Différé : charge externe trop élevée.')
 dest=BUILD/('od-benchmark-'+str(time.time_ns()));dest.mkdir(parents=True,exist_ok=True)
 (dest/'conditions.json').write_text(json.dumps({'load_before':os.getloadavg(),'cpu_count':os.cpu_count(),'started_ns':time.time_ns(),'binary_sha256':hashlib.sha256((BUILD/'od-cargo/release/od').read_bytes()).hexdigest()},indent=2)+'\n')
 # Deux instantanés système avant chronométrage ; aucune liste d'applications privées.
 activity=subprocess.check_output(['top','-l','2','-s','1','-n','0'],text=True,env=dict(os.environ,LC_ALL='C'))
 (dest/'activity-before.txt').write_text(activity)
 idle=re.findall(r'([0-9.]+)% idle',activity)
 if not idle or float(idle[-1])<80:sys.exit('Différé : CPU externe trop occupé.')
 workers=external_workers();(dest/'external-workers-before.json').write_text(json.dumps(workers,indent=2)+'\n')
 if any(w['cpu_percent']>10 for w in workers):sys.exit('Différé : compilation ou QEMU externe actif.')
 results=[];env=dict(os.environ,LC_ALL='C');tools={'Nova':BUILD/'od-cargo/release/od','GNU':pathlib.Path('/opt/homebrew/bin/god')}
 workloads=[(128,['-t','x1'],'file'),(1048576,['-t','x1'],'file'),(1048576,['-t','fD'],'file'),(1048576,['-v','-t','o2'],'file'),(1048576,['-t','c'],'file'),(1048576,['-S','3'],'file'),(8388608,['-t','fD'],'file'),(8388608,['-t','x1'],'file'),(8388608,['-t','fD'],'pipe'),(8388608,['-t','x1'],'pipe')]
 if len(sys.argv)>2 and sys.argv[2]=='pipes':workloads=[w for w in workloads if w[2]=='pipe']
 for size,args,mode in workloads:
  data=dest/f'input-{size}-{args[-1]}';data.write_bytes(((b'A'*79+b'\0')*(size//80+1))[:size] if args==['-S','3'] else random.Random(2700240).randbytes(size) if size>1048576 else (bytes(range(256))*(size//256+1))[:size])
  payload=data.read_bytes() if mode=='pipe' else None
  def command(exe):return [str(exe),*args]+([] if mode=='pipe' else [str(data)])
  for name,exe in tools.items():
   with (dest/(name+'.output')).open('wb') as out:subprocess.run(command(exe),input=payload,stdout=out,env=env,check=True)
  if (dest/'Nova.output').read_bytes()!=(dest/'GNU.output').read_bytes():raise RuntimeError('Sorties différentes : mesure interdite')
  for _ in range(3):
   for exe in tools.values():subprocess.run(command(exe),input=payload,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env,check=True)
  samples={'Nova':[],'GNU':[]}
  for i in range(5):
   for name in (['Nova','GNU'] if i%2==0 else ['GNU','Nova']):
    if size==128:
     raw=[]
     for _ in range(50):
      start=time.perf_counter();child=subprocess.Popen([str(tools[name]),*args,str(data)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env)
      pid,status,usage=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status);stderr=child.stderr.read();assert child.returncode==0 and not stderr
      raw.append({'wall':time.perf_counter()-start,'user_seconds':usage.ru_utime,'system_seconds':usage.ru_stime,'rss_bytes':usage.ru_maxrss})
     wall=statistics.mean(x['wall']for x in raw)
     samples[name].append({'wall':wall,'bytes':size,'bytes_per_second':size/wall,'raw':raw,'load_after':os.getloadavg(),'method':'mean of 50 direct launches'})
    else:
     log=dest/f'{size}-{args[-1]}-{mode}-{i}-{name}.time';start=time.perf_counter()
     with log.open('wb') as err:subprocess.run(['/usr/bin/time','-l',*command(tools[name])],input=payload,stdout=subprocess.DEVNULL,stderr=err,env=env,check=True)
     wall=time.perf_counter()-start
     usage=log.read_text();cpu=re.search(r'([0-9.]+) user\s+([0-9.]+) sys',usage);rss=re.search(r'(\d+)\s+maximum resident set size',usage)
     samples[name].append({'wall':wall,'bytes':size,'bytes_per_second':size/wall,'user_seconds':float(cpu[1]) if cpu else None,'system_seconds':float(cpu[2]) if cpu else None,'rss_bytes':int(rss[1]) if rss else None,'resource_log':str(log),'load_after':os.getloadavg()})
  med={k:statistics.median(x['wall'] for x in v) for k,v in samples.items()};ratio=med['Nova']/med['GNU'];results.append({'size':size,'args':args,'input_mode':mode,'samples':samples,'input_sha256':hashlib.sha256(data.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256((dest/'Nova.output').read_bytes()).hexdigest(),'output_lines':(dest/'Nova.output').read_bytes().count(b'\n'),'dispersion':{k:{'min':min(x['wall'] for x in v),'max':max(x['wall'] for x in v),'p95_nearest_rank':max(x['wall'] for x in v)}for k,v in samples.items()},'median':med,'ratio':ratio,'pass':ratio<=1.10})
  (dest/'results.json').write_text(json.dumps(results,indent=2)+'\n')
  print(size,args,mode,med,ratio,'OK' if ratio<=1.10 else 'ÉCHEC',flush=True)
 (dest/'results.json').write_text(json.dumps(results,indent=2)+'\n')

 activity_after=subprocess.check_output(['top','-l','2','-s','1','-n','0'],text=True,env=dict(os.environ,LC_ALL='C'))
 (dest/'activity-after.txt').write_text(activity_after)
 idle_after=re.findall(r'([0-9.]+)% idle',activity_after)
 workers_after=external_workers();(dest/'external-workers-after.json').write_text(json.dumps(workers_after,indent=2)+'\n')
 environment_ok=not any(w['cpu_percent']>10 for w in workers_after) and bool(idle_after) and float(idle_after[-1])>=80 and os.getloadavg()[0]<=max(2,(os.cpu_count() or 1)/2)
 (dest/'qualification.json').write_text(json.dumps({'environment_ok':environment_ok,'all_ratios_pass':all(r['pass'] for r in results),'load_after':os.getloadavg()},indent=2)+'\n')
 sys.exit(not environment_ok or any(not result['pass'] for result in results))
