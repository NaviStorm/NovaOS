"""Témoin borné du cas GNU chaînes/limite ; aucune sortie illimitée conservée."""
from paths import BUILD, ARCHIVES, HISTORICAL
import json,os,pathlib,subprocess,time,hashlib
from exclusive import exclusive
root=pathlib.Path(__file__).resolve().parent.parent
with exclusive('OD témoin borné GNU strings limite'):
 out=BUILD/('od-gnu-strings-'+str(time.time_ns()));out.mkdir()
 data=(root/'livraison-od-0240/corpus-native.bin').read_bytes()
 rows=[]
 for binary in ['/opt/homebrew/bin/god',str(BUILD/'od-cargo/release/od')]:
  start=time.monotonic()
  try:
   p=subprocess.run([binary,'-An','-S0','-N1'],input=data,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=2,env=dict(os.environ,LC_ALL='C'))
   result={'status':p.returncode,'stderr':p.stderr.hex(),'timeout':False}
  except subprocess.TimeoutExpired:result={'timeout':True,'deadline_seconds':2}
  rows.append(dict(binary_sha256=hashlib.sha256(pathlib.Path(binary).read_bytes()).hexdigest(),duration_seconds=time.monotonic()-start,**result))
 (out/'results.json').write_text(json.dumps({'args':['-An','-S0','-N1'],'input_sha256':hashlib.sha256(data).hexdigest(),'observations':rows,'state':'divergence conservée'},indent=2)+'\n')
 print(out,flush=True)
