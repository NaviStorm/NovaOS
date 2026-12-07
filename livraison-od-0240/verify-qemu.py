"""Relecture stricte des quatre preuves invitées, y compris stderr des producteurs."""
import hashlib,json,pathlib,re,sys
proof=pathlib.Path(sys.argv[1]);rows=[]
for arch in ('aarch64','x86_64'):
 for sector in (512,4096):
  folder=proof/f'{arch}-{sector}';path=folder/'results.json'
  d=json.loads(path.read_text());serial=(folder/'invite.serial').read_bytes()
  assert d['success'] and len(d['tests'])==110
  assert hashlib.sha256(serial).hexdigest()==d['serial_sha256']
  keys=re.findall(rb'NXFLUX pid=(\d+) fd=([12]) octets=',serial)
  assert len(keys)==len(set(keys)), 'Trame agrégée dupliquée'
  for t in d['tests']:
   assert t['pass'] and t['status']==t['expected']['status']
   consumers=[f for f in t['frames'].values() if '1' in f]
   assert consumers==[{'1':t['expected']['stdout'],'2':t['expected']['stderr']}]
   assert all(not f.get('2') for f in t['frames'].values() if '1' not in f), 'Erreur du producteur de pipe'
  rows.append({'profile':folder.name,'executed':len(d['tests']),'results_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'success':True})
result={'state':'laboratoire uniquement','profiles':rows,'producer_stderr_verified':True}
(proof/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
