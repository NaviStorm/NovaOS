"""Construit les deux PE du laboratoire avec les correctifs existants audités."""
from paths import BUILD,HISTORICAL,ROOT
from pathlib import Path
import hashlib,subprocess,tarfile,json,os
source=HISTORICAL/'preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d'
out=BUILD/'loader-lab';out.mkdir(exist_ok=False)
with tarfile.open(source) as t:t.extractall(out,filter='data')
src=out/'limine-10.8.5'
patch=ROOT/'novaOS/user/novaauth/service/limine_qemu/carte-complete.patch'
subprocess.run(['patch','-F0','-p1','-i',str(patch)],cwd=src,check=True)
common=(ROOT/'novaOS/boot/preparation-a8/limine.patch').read_text().split('--- a/common/entry.s3.c',1)[1]
common='--- a/common/entry.s3.c'+common
subprocess.run(['patch','-F0','-p1'],input=common.encode(),cwd=src,check=True)
subprocess.run(['./configure','--enable-uefi-aarch64','--enable-uefi-x86-64'],cwd=src,check=True)
subprocess.run(['make','-j','2','limine-uefi-aarch64','limine-uefi-x86-64'],cwd=src,check=True)
(out/'provenance.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'patches':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (patch,ROOT/'novaOS/boot/preparation-a8/limine.patch')},'scope':'QEMU only; common no-NVRAM hunks; no A8 hardware hunk','pe':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (src/'bin').glob('BOOT*.EFI')}},indent=2)+'\n')
