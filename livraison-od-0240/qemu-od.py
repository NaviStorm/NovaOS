"""Exécution des vrais ELF OD signés ; les témoins GNU sont produits hors invité."""
import hashlib,json,os,pathlib,re,subprocess,sys,time,shutil
sys.dont_write_bytecode=True
from exclusive import exclusive
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'novaOS/user/novaauth/service'))
from paquet_qemu import Serial,prepare_vm,digest
base=root.parent/'preuves-lancement-generique-elf/bail-novaauth-n13nye5a/final'
reference=json.loads((root/'novaOS/docs/validation/bail-elf-0240.json').read_text())
fixtures=pathlib.Path(sys.argv[1]);proof=pathlib.Path(sys.argv[2]);proof.mkdir(parents=True,exist_ok=False)
data=(root/'livraison-od-0240/corpus-native.bin').read_bytes()
cases=[(['-An','-tx1','-N12'],False),(['-An','-tfD','-N8'],False),(['-An','-tfH','-N4'],False),(['-An','-tfB','-N4'],False),(['--endian=big','-An','-tu2','-N4'],False),(['-An','-tx1','-N12'],True),(['-An','-tx1','-N4'],True),(['-An','-tc','-N4'],False),(['-N0'],False),(['-An','-S1','-N2'],False),(['-An','-v','-w4','-tx1','-N12'],False),(['-j999'],False)]
# Chaque format et chaque alias est réellement exécuté dans chaque invité.
formats=['a','c']+[k+n for k in 'doux' for n in ['1','2','4','8','C','S','I','L']]+['f','f2','f4','f8','fH','fB','fF','fD','fL']
cases += [(['-An','-N2','-t'+fmt],False) for fmt in formats]
cases += [(['-N2','-'+alias],False) for alias in 'abcdiefilosxDFHILOXBh']
cases += [(['--address-radix=x','--skip-bytes=1','--read-bytes=2','--format=x1','--width=8','--output-duplicates'],False),(['--strings=1','--read-bytes=2'],False),(['--traditional','-An','-N1','-tx1','-tc','@input','+0','+20'],False),(['-An','-j'+str(len(data)-1),'-N2','-tx1','@input','@input'],False),(['-Nbad'],False),(['-w0'],False),(['--version'],False)]
for fmt,start,size in [('fD',12,8),('fH',76,2),('fB',92,2)]:
 cases += [(['-An','-j'+str(start+i*size),'-N'+str(size),'-t'+fmt],False) for i in range(8)]
cases += [(['-An','-j68','-N8','-td8'],False),(['-An','-j68','-N8','-tu8'],False),(['-An','-j68','-N8','-td1'],False),(['-An','-j68','-N4','-tc'],False)]
# Éliminer uniquement les commandes strictement identiques, pas leurs résultats.
cases=list(dict.fromkeys((tuple(a),p) for a,p in cases))
with exclusive('oracles GNU OD pour les invités'):
 oracle=proof/'oracle'/'od';oracle.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',oracle)
 assert hashlib.sha256(oracle.read_bytes()).hexdigest()=='d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d'
 oracle_input=proof/'oracle-input.bin';oracle_input.write_bytes(data)
 oracles=[]
 for args,pipe in cases:
  if args==('--version',):
   oracles.append((0,b'od (NovaOS) 0.24.0\nMIT License. Written by NovaOS contributors.\n',b''));continue
  p=subprocess.run([str(oracle),*[str(oracle_input) if a=='@input' else a for a in args]],input=data,capture_output=True,timeout=5,env=dict(os.environ,LC_ALL='C'))
  assert len(p.stdout)<=64 and len(p.stderr)<=64
  oracles.append((p.returncode,p.stdout,p.stderr))
 (proof/'oracles.json').write_text(json.dumps([{'args':a,'pipe':p,'reference':'Nova identity' if a==('--version',) else 'GNU 9.12','stdout':o[1].hex(),'stderr':o[2].hex(),'status':o[0]}for (a,p),o in zip(cases,oracles)],indent=2)+'\n')
for arch in ['aarch64','x86_64']:
 for sector in [512,4096]:
  # Chaque profil reprend une genèse fictive ; jamais une image personnelle.
  iso=base/f'bail-{arch}.iso'
  dest=proof/f'{arch}-{sector}';record={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'source_status':subprocess.check_output(['git','status','--short'],cwd=root,text=True),'qemu_version':subprocess.check_output(['qemu-system-'+arch,'--version'],text=True).splitlines()[0],'architecture':arch,'sector':sector,'input_sha256':hashlib.sha256(data).hexdigest(),'iso':str(iso),'package_sha256':digest(fixtures/(arch+'.nxp')),'tests':[],'success':False}
  with exclusive(f'QEMU OD {arch} P9/{sector}'):
   record['iso_sha256']=digest(iso)
   assert record['iso_sha256']==reference['isos'][arch]['sha256'],'ISO différente du profil qualifié'
   assert (fixtures/'distribution.pub').read_bytes() in iso.read_bytes(),'clé publique absente de cette ISO'
   record['iso_source_commit']=reference['commit_fonctionnel']
   argv,env,disk,authority=prepare_vm(arch,sector,iso,fixtures/f'genesis-{arch}-{sector}',dest,'')
   record.update(command=argv,p9_before=digest(disk),authority_before=digest(authority))
   with (dest/'invite.serial').open('xb') as trace,subprocess.Popen(argv,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0) as vm:
    term=Serial(vm,trace)
    try:
     term.expect(rb'nsh> ')
     rc,_=term.command('cd /travail');assert rc==0,('cd /travail',rc)
     for case_index,((args,pipe),expected) in enumerate(zip(cases,oracles),1):
      began=time.monotonic()
      rc,_=term.command('session reauthentifier');assert rc==0,('réauthentification',rc)
      command=('cat donnees.tsv | od ' if pipe else 'od ')+' '.join('donnees.tsv' if a=='@input' else a for a in args)+('' if pipe or '@input' in args else ' donnees.tsv')
      start=term.offset;term.submit(command+'; echo NXR_$?__FIN');status=term.expect(rb'NXR_(\d+)__FIN\r?\n');term.expect(rb'nsh> ');out=bytes(term.data[start:term.offset])
      frames=re.findall(rb'NXFLUX pid=(\d+) fd=([12]) octets=(\d+) prefixe=([0-9a-f]*)',out)
      found={}
      for pid,fd,n,h in frames:
       blob=bytes.fromhex(h.decode());assert len(blob)==int(n)<=64
       found.setdefault(int(pid),{})[int(fd)]=blob
      candidates=[(pid,f)for pid,f in found.items()if 1 in f]
      row={'case':case_index,'duration_seconds_lab':time.monotonic()-began,'command':command,'status':int(status[1]),'frames':{str(p):{str(fd):v.hex()for fd,v in f.items()}for p,f in found.items()},'expected':{'status':expected[0],'stdout':expected[1].hex(),'stderr':expected[2].hex()},'pass':False};record['tests'].append(row)
      assert int(status[1])==expected[0] and len(candidates)==1 and candidates[0][1]=={1:expected[1],2:expected[2]},row
      row['pass']=True
      (dest/'results.json').write_text(json.dumps(record,indent=2)+'\n')
      if case_index%10==0:print(arch,sector,case_index,'/',len(cases),'cas réussis',flush=True)
     term.send(b'exit\n');term.expect(rb'absents=0x0 muets=0x0');record['success']=True
    except (AssertionError,TimeoutError,EOFError,OSError) as e:record['error']=str(e)
    finally:
     if vm.poll() is None:vm.terminate()
     try:vm.wait(timeout=15)
     except subprocess.TimeoutExpired:vm.kill();vm.wait()
   record.update(p9_after=digest(disk),authority_after=digest(authority),serial_sha256=digest(dest/'invite.serial'))
   (dest/'results.json').write_text(json.dumps(record,indent=2)+'\n')
  print(arch,sector,record['success'],len(record['tests']),record.get('error',''),flush=True)
  if not record['success']:sys.exit(1)
