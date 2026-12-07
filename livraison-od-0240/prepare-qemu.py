"""Signature réelle et provisionnement sur copies fictives, aucun secret archivé."""
from paths import BUILD, ARCHIVES, HISTORICAL
import hashlib,json,pathlib,runpy,shutil,struct,subprocess,sys,os
sys.dont_write_bytecode=True
root=pathlib.Path(__file__).resolve().parent.parent
from exclusive import exclusive
with exclusive('signature et fixtures OD'):
 base=HISTORICAL/'preuves-lancement-generique-elf'
 # Dépendance historique privée conservée en place ; lecture seule, sans accumulation.
 key=root.parent/'autorite-distribution-laboratoire.htnURJzQ/distribution.pem'
 openssl='/opt/homebrew/bin/openssl'
 public=subprocess.check_output([openssl,'pkey','-in',str(key),'-pubout','-outform','DER'])
 assert public==(base/'temoin-installation-rdft0q53/paquets/distribution.spki').read_bytes()
 # La clé reste dans son emplacement privé ; seuls manifeste, signature et clé publique sortent.
 build=runpy.run_path(str(root/'novaOS/user/novaauth/service/paquet_lab.py'))['build']
 repeat=int(os.environ.get('OD_FIXTURE_REPEAT','1'));assert repeat in (1,12)
 dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=False)
 (dest/'fixture-source.rs').write_bytes((root/'livraison-od-0240/lab/src/main.rs').read_bytes())
 (dest/'prepare-source.py').write_bytes(pathlib.Path(__file__).read_bytes())
 (dest/'distribution.pub').write_bytes(public[-32:]);(dest/'distribution.spki').write_bytes(public)
 (dest/'signing-tool.json').write_text(json.dumps({'openssl_version':subprocess.check_output([openssl,'version'],text=True).strip(),'authority_spki_sha256':hashlib.sha256(public).hexdigest(),'input_sha256':hashlib.sha256((root/'livraison-od-0240/corpus-native.bin').read_bytes()*repeat).hexdigest(),'input_repeat':repeat,'long_input_sha256':hashlib.sha256((root/'livraison-od-0240/corpus-native.bin').read_bytes()*12).hexdigest(),'fixture_source_sha256':hashlib.sha256((root/'livraison-od-0240/lab/src/main.rs').read_bytes()).hexdigest(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()},indent=2)+'\n')
 for arch,target in [('aarch64','aarch64-unknown-none-softfloat'),('x86_64','x86_64-unknown-none')]:
  elf=BUILD/'od-native'/target/'release/od'
  stamp=json.loads(elf.with_suffix('.build.json').read_text());assert stamp['binary_sha256']==hashlib.sha256(elf.read_bytes()).hexdigest()
  assert all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h for p,h in stamp['sources'].items())
  (dest/(arch+'.build.json')).write_text(json.dumps(stamp,indent=2)+'\n')
  manifest,payload=build(b'NovaODQualif0001',1,arch,[('od',elf)])
  mp=dest/(arch+'.manifest');mp.write_bytes(manifest);signature=dest/(arch+'.signature')
  subprocess.run([openssl,'pkeyutl','-sign','-rawin','-inkey',str(key),'-in',str(mp),'-out',str(signature)],check=True)
  subprocess.run([openssl,'pkeyutl','-verify','-rawin','-pubin','-inkey',str(dest/'distribution.spki'),'-keyform','DER','-in',str(mp),'-sigfile',str(signature)],check=True)
  packet=dest/(arch+'.nxp');packet.write_bytes(struct.pack('<I',len(manifest))+manifest+signature.read_bytes()+payload)
  for sector in (512,4096):
   source=base/'temoin-installation-rdft0q53'/f'installation-{arch}-{sector}';copy=dest/f'genesis-{arch}-{sector}';copy.mkdir()
   inputs={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in ('identites.p9','autorite.raw')}
   for name in inputs:shutil.copyfile(source/name,copy/name)
   (copy/'provenance.json').write_text(json.dumps({'source':str(source),'sha256':inputs,'cat_package_sha256':hashlib.sha256((base/'temoin-installation-rdft0q53/paquets'/f'{arch}-cat.nxp').read_bytes()).hexdigest()},indent=2)+'\n')
   subprocess.run([str(BUILD/'od-fixture/release/od-qualification-fixture'),str(copy),str(sector),arch,str(dest/'distribution.pub'),str(packet),str(base/'temoin-installation-rdft0q53/paquets'/f'{arch}-cat.nxp'),str(repeat)],check=True)
 (dest/'public-artifacts.json').write_text(json.dumps({str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()},indent=2)+'\n')
