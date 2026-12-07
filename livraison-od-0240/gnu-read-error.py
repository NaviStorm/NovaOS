"""Reproducteur original : stabilité de l'oracle après une erreur de lecture."""
from paths import BUILD, ARCHIVES, HISTORICAL
import hashlib,json,os,pathlib,subprocess,time
from exclusive import exclusive
root=pathlib.Path(__file__).resolve().parent.parent
with exclusive('reproduction erreur de lecture GNU OD'):
 proof=BUILD/('od-gnu-read-error-'+str(time.time_ns()));proof.mkdir()
 source=proof/'input';source.write_bytes(bytes(range(256)))
 oracle=pathlib.Path('/opt/homebrew/bin/god')
 library=proof/'allocator.dylib'
 subprocess.run(['cc','-dynamiclib','-O2',str(root/'livraison-od-0240/allocator-probe.c'),'-o',str(library)],check=True)
 records=[]
 for mode in ['normal','prescribble','filled']:
  env=dict(os.environ,LC_ALL='C')
  if mode=='prescribble':env['MallocPreScribble']='1'
  if mode=='filled':env.update(DYLD_INSERT_LIBRARIES=str(library),OD_ALLOC_FILL='1',OD_ALLOC_TRACE=str(proof/'allocation.trace'))
  command=[str(oracle),'-j1',str(proof),str(source)]
  result=subprocess.run(command,capture_output=True,env=env,timeout=15)
  (proof/(mode+'.stdout')).write_bytes(result.stdout)
  (proof/(mode+'.stderr')).write_bytes(result.stderr)
  records.append({'mode':mode,'command':command,'status':result.returncode,'stdout_hex':result.stdout.hex(),'stderr_hex':result.stderr.hex()})
 report={'oracle_sha256':hashlib.sha256(oracle.read_bytes()).hexdigest(),'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'runs':records,'allocator_changes_output':records[0]['stdout_hex']!=records[2]['stdout_hex']}
 (proof/'results.json').write_text(json.dumps(report,indent=2)+'\n')
 print(proof)
 print('Sortie dépendante de l’allocateur :',report['allocator_changes_output'])
