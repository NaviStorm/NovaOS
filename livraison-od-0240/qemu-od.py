"""Exécution des vrais ELF OD signés ; les témoins GNU sont produits hors invité."""
import hashlib,json,os,pathlib,re,subprocess,sys,time,shutil,importlib.util
from paths import BUILD, ARCHIVES, HISTORICAL
sys.dont_write_bytecode=True
from exclusive import exclusive
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'novaOS/user/novaauth/service'))
from paquet_qemu import Serial,prepare_vm,digest
base=HISTORICAL/'preuves-lancement-generique-elf/bail-novaauth-n13nye5a/final'
reference=json.loads((root/'novaOS/docs/validation/bail-elf-0240.json').read_text())
fixtures=pathlib.Path(sys.argv[1]);proof=pathlib.Path(sys.argv[2]);proof.mkdir(parents=True,exist_ok=False)
(proof/'harness-source.py').write_bytes(pathlib.Path(__file__).read_bytes())
data=(root/'livraison-od-0240/corpus-native.bin').read_bytes()
long_source=os.environ.get('OD_QEMU_LONG_INPUT','multiple')
assert long_source in ('multiple','single')
if long_source=='single':
 meta=json.loads((fixtures/'signing-tool.json').read_text())
 assert meta['input_repeat']==12 and meta['input_sha256']==hashlib.sha256(data*12).hexdigest()
 assert int(os.environ.get('OD_QEMU_FIRST_CASE','1'))>=5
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
if os.environ.get('OD_QEMU_SUITE')=='pipes':
 # Plusieurs messages réels, franchissement de trame et EOF ; droits et paquets inchangés.
 cases=[(tuple(args),copies) for args,copies in [
  (['-An','-tx1','-j127','-N3'],2),
  (['-An','--endian=big','-tfH','-j107','-N4'],2),
  (['-An','-tx1','-j210','-N10'],2),
  (['-An','-tx1','-j320'],3),
  (['-An','-tx1','-j1295','-N2'],12),
  (['-An','-tx1','-j1296'],12),
  (['-An','-tx1','-j1297'],12),
 ]]
with exclusive('oracles GNU OD pour les invités'):
 oracle=proof/'oracle'/'od';oracle.parent.mkdir();shutil.copy2('/opt/homebrew/bin/god',oracle)
 assert hashlib.sha256(oracle.read_bytes()).hexdigest()=='d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d'
 oracle_input=proof/'oracle-input.bin';oracle_input.write_bytes(data)
 oracles=[]
 for args,pipe in cases:
  if args==('--version',):
   oracles.append((0,b'od (NovaOS) 0.24.0\nMIT License. Written by NovaOS contributors.\n',b''));continue
  p=subprocess.run([str(oracle),*[str(oracle_input) if a=='@input' else a for a in args]],input=data*(int(pipe) if pipe else 1),capture_output=True,timeout=5,env=dict(os.environ,LC_ALL='C'))
  assert len(p.stdout)<=64 and len(p.stderr)<=64
  oracles.append((p.returncode,p.stdout,p.stderr))
 (proof/'oracles.json').write_text(json.dumps([{'args':a,'pipe':p,'reference':'Nova identity' if a==('--version',) else 'GNU 9.12','stdout':o[1].hex(),'stderr':o[2].hex(),'status':o[0]}for (a,p),o in zip(cases,oracles)],indent=2)+'\n')
spec=importlib.util.spec_from_file_location('od_qemu_lab',root/'livraison-od-0240/qemu-lab.py')
lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
from bloc_qemu import command as block_command
for arch in ['aarch64','x86_64']:
 if os.environ.get('OD_QEMU_ARCH') not in (None,arch):continue
 with exclusive(f'QEMU OD {arch} deux profils P9'):
  original=base/f'bail-{arch}.iso'
  assert digest(original)==reference['isos'][arch]['sha256'],'ISO source différente du profil conservé'
  media=proof/('media-'+arch);media.mkdir()
  kernel=media/'kernel-historique.elf'
  kernel.write_bytes(subprocess.check_output(['/usr/bin/tar','-xOf',original,'boot/novaos.elf']))
  assert (fixtures/'distribution.pub').read_bytes() in kernel.read_bytes(),'clé publique absente du noyau laboratoire'
  iso=lab.make_iso(arch,kernel,media,'novaauth-sessions')
  try:
   with lab.firmware(arch,media) as (code,bank,inspect,firmware):
    for sector in [int(s) for s in os.environ.get('OD_QEMU_SECTORS','512,4096').split(',')]:
     assert sector in (512,4096)
     dest=proof/f'{arch}-{sector}'
     record={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'source_status':subprocess.check_output(['git','status','--short'],cwd=root,text=True),'qemu_version':subprocess.check_output(['qemu-system-'+arch,'--version'],text=True).splitlines()[0],'architecture':arch,'sector':sector,'suite':os.environ.get('OD_QEMU_SUITE','formats'),'long_pipe_source':long_source,'fixture_input_sha256':json.loads((fixtures/'signing-tool.json').read_text())['input_sha256'],'long_input_sha256':hashlib.sha256(data*12).hexdigest(),'input_sha256':hashlib.sha256(data).hexdigest(),'iso':str(iso),'iso_sha256':digest(iso),'original_iso_sha256':digest(original),'kernel_sha256':digest(kernel),'iso_source_commit':reference['commit_fonctionnel'],'package_sha256':digest(fixtures/(arch+'.nxp')),'selected_cases':list(range(int(os.environ.get('OD_QEMU_FIRST_CASE','1')),min(len(cases),int(os.environ.get('OD_QEMU_LAST_CASE',str(len(cases)))))+1)),'tests':[],'success':False,'scope':'ELF OD réel sous nsh de laboratoire historique, noyau sans extension IPC OD'}
     _,env,disk,authority=prepare_vm(arch,sector,iso,fixtures/f'genesis-{arch}-{sector}',dest,'')
     desc=dest/'disque.vmdk'
     blocks=block_command(arch,sector,desc)[2:]
     blocks=[arg.replace('format=raw','format=vmdk') for arg in blocks]
     argv=lab.command(arch,iso,code,bank,384,2)+blocks+['-serial','stdio']
     if arch=='aarch64' and os.environ.get('OD_QEMU_ACCEL')=='hvf':
      argv[argv.index('-accel')+1]='hvf';argv[argv.index('-cpu')+1]='host'
     record['accelerator']=argv[argv.index('-accel')+1]
     record.update(command=argv,p9_before=digest(disk),authority_before=digest(authority),firmware_before=inspect())
     firmware['boots'].append(record)
     with (dest/'invite.serial').open('xb') as trace,subprocess.Popen(argv,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0) as vm:
      term=Serial(vm,trace)
      try:
       term.expect(rb'nsh> ')
       rc,_=term.command('cd /travail');assert rc==0,('cd /travail',rc)
       for case_index,((args,pipe),expected) in enumerate(zip(cases,oracles),1):
        if case_index not in record['selected_cases']:continue
        began=time.monotonic()
        rc,_=term.command('session reauthentifier');assert rc==0,('réauthentification',rc)
        producer='donnees.tsv' if long_source=='single' and int(pipe)==12 else ' '.join(['donnees.tsv']*int(pipe))
        command=('cat '+producer+' | od ' if pipe else 'od ')+' '.join('donnees.tsv' if a=='@input' else a for a in args)+('' if pipe or '@input' in args else ' donnees.tsv')
        # Le cas à douze ouvertures a expiré à 55 s ; rejeu borné à 180 s.
        deadline=180 if int(pipe)>3 and long_source=='multiple' else 55
        record['command_deadline_seconds']=deadline
        start=term.offset;term.submit(command+'; echo NXR_$?__FIN');status=term.expect(rb'NXR_(\d+)__FIN\r?\n',seconds=deadline);term.expect(rb'nsh> ');out=bytes(term.data[start:term.offset])
        frames=re.findall(rb'NXFLUX pid=(\d+) fd=([12]) octets=(\d+) prefixe=([0-9a-f]*)',out)
        found={}
        for pid,fd,n,h in frames:
         blob=bytes.fromhex(h.decode());assert len(blob)==int(n)<=64
         found.setdefault(int(pid),{})[int(fd)]=blob
        candidates=[(pid,f)for pid,f in found.items()if 1 in f]
        row={'case':case_index,'duration_seconds_lab':time.monotonic()-began,'command':command,'status':int(status[1]),'frames':{str(p):{str(fd):v.hex()for fd,v in f.items()}for p,f in found.items()},'expected':{'status':expected[0],'stdout':expected[1].hex(),'stderr':expected[2].hex()},'pass':False};record['tests'].append(row)
        assert int(status[1])==expected[0] and len(candidates)==1 and candidates[0][1]=={1:expected[1],2:expected[2]},row
        assert all(not f.get(2) for p,f in found.items() if 1 not in f),'Erreur du producteur'
        row['pass']=True
        (dest/'results.json').write_text(json.dumps(record,indent=2)+'\n')
        if case_index%10==0:print(arch,sector,case_index,'/',len(cases),'cas réussis',flush=True)
       term.send(b'exit\n');term.expect(rb'absents=0x0 muets=0x0');record['success']=True
      except (AssertionError,TimeoutError,EOFError,OSError,KeyboardInterrupt) as e:record['error']=repr(e)
      finally:
       if vm.poll() is None:vm.terminate()
       try:vm.wait(timeout=15)
       except subprocess.TimeoutExpired:vm.kill();vm.wait()
     record.update(p9_after=digest(disk),authority_after=digest(authority),serial_sha256=digest(dest/'invite.serial'),firmware_after=inspect())
     # Ces seuls supports privés ont été créés ci-dessus ; le processus vient d'être attendu.
     for path in [desc,disk,authority]:path.unlink()
     record['temporary_disks_removed']=True
     (dest/'results.json').write_text(json.dumps(record,indent=2)+'\n')
     print(arch,sector,record['success'],len(record['tests']),record.get('error',''),flush=True)
     if not record['success']:sys.exit(1)
  finally:
   iso.unlink();kernel.unlink()
