"""Supports QEMU OD jetables et politique UEFI du laboratoire existant."""
from paths import ROOT,BUILD
from pathlib import Path
from contextlib import contextmanager
import hashlib,io,json,os,shutil,subprocess,sys,tarfile
from uuid import UUID
sys.path.insert(0,str(ROOT/'novaOS/boot/preparation-a8'))
from banque import records,comparer_bases,BASES
from developpement import verifier_journal
LIMINE=('LimineLastBootedEntry',UUID('513ee0d0-6e43-cb05-b272-f146a2fcb88a').bytes_le)
def digest(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,data):Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
@contextmanager
def firmware(arch,out):
 """L'appelant détient le verrou commun et arrête ses enfants avant de sortir."""
 fw=Path('/opt/homebrew/share/qemu')
 code=fw/('edk2-aarch64-code.fd' if arch=='aarch64' else 'edk2-x86_64-secure-code.fd')
 source=fw/'edk2-arm-vars.fd' if arch=='aarch64' else ROOT/'novaOS/docs/validation/diagnostic-uefi-5m/supports.tar.gz'
 hashes={str(p):digest(p) for p in (code,source)}
 if arch=='x86_64':
  assert hashes[str(code)]=='32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a'
  assert hashes[str(source)]=='89a08e1980ebd69c2e55f8cc7aa6d6e123b1a8ce927f7dc6fbfc37f44daf3a8c'
  with tarfile.open(source) as t:raw=t.extractfile('inactif.fd').read()
  assert hashlib.sha256(raw).hexdigest()=='8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0'
 else:raw=source.read_bytes()
 initial=records(raw)
 if arch=='aarch64':assert not initial
 else:assert [v[1] for k,v in initial.items() if k[0]=='SecureBootEnable']==[b'\0']
 bank=out/'admission.fd';bank.write_bytes(raw);bank.chmod(0o600)
 def inspect():
  data=bank.read_bytes();state=records(data)
  if arch=='aarch64':
   assert not any(k[0] in (*BASES,'SecureBootEnable','CustomMode','certdb','VendorKeysNv') or k==LIMINE for k in state)
   bases={n:'absente' for n in BASES}
  else:
   db,=(hashlib.sha256(v[1]).hexdigest() for k,v in initial.items() if k[0]=='db')
   bases=comparer_bases(initial,state,db)
   assert state.get(LIMINE)==initial.get(LIMINE)
  exceptions=verifier_journal(data,bases,LIMINE)
  if arch=='aarch64':assert not exceptions
  return dict(sha256=hashlib.sha256(data).hexdigest(),bases=bases,exceptions=exceptions,variables=sorted(n for n,g in state))
 report={'originals':hashes,'initial':inspect(),'boots':[]}
 try:yield code,bank,inspect,report
 finally:
  try:
   report['final']=inspect()
   assert all(digest(Path(p))==h for p,h in hashes.items())
   report['originals_unchanged']=True
  finally:
   bank.unlink();report['temporary_removed']=not bank.exists();save(out/'firmware.json',report)
def command(arch,iso,code,bank,ram=384,cpus=1):
 if arch=='aarch64':
  args=['qemu-system-aarch64','-machine','virt,gic-version=2','-cpu','max','-device','ramfb','-device','virtio-scsi-pci','-drive',f'if=none,id=cd,file={iso},format=raw,readonly=on,media=cdrom','-device','scsi-cd,drive=cd,bootindex=1']
 else:
  args=['qemu-system-x86_64','-machine','q35,smm=on','-cpu','max','-vga','std','-global','driver=cfi.pflash01,property=secure,value=on','-cdrom',str(iso),'-boot','order=d']
 return args+['-accel','tcg','-m',str(ram),'-smp',str(cpus),'-nic','none','-no-reboot','-display','none','-monitor','none','-drive',f'if=pflash,unit=0,format=raw,readonly=on,file={code}','-drive',f'if=pflash,unit=1,format=raw,file={bank}']
def make_iso(arch,kernel,out,scenario='ipc-test'):
 from pyfatfs.PyFat import PyFat
 from pyfatfs.PyFatFS import PyFatFS
 stage=out/'stage';(stage/'boot').mkdir(parents=True);(stage/'EFI/BOOT').mkdir(parents=True)
 loader=BUILD/'loader-lab/limine-10.8.5/bin'/('BOOTAA64.EFI' if arch=='aarch64' else 'BOOTX64.EFI')
 pe=loader.read_bytes()
 esps={'/EFI/BOOT/BOOTX64.EFI':pe} if arch=='x86_64' else {'/EFI/BOOT/LIMINE.EFI':pe,'/EFI/BOOT/BOOTAA64.EFI':(BUILD/'relay/BOOTAA64.EFI').read_bytes()}
 esp=stage/'boot/esp.bin'
 with esp.open('xb') as f:f.truncate(8<<20)
 fat=PyFat();fat.mkfs(str(esp),fat_type=PyFat.FAT_TYPE_FAT16,size=8<<20);fat.close()
 with PyFatFS(str(esp)) as fs:
  fs.makedirs('/EFI/BOOT')
  for name,data in esps.items():fs.writebytes(name,data);(stage/name[1:]).write_bytes(data)
 with PyFatFS(str(esp),read_only=True) as fs:
  for name,data in esps.items():assert fs.readbytes(name)==data
 shutil.copyfile(kernel,stage/'boot/novaos.elf')
 (stage/'limine.conf').write_text('timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n/NovaOS OD laboratory\n    protocol: limine\n    path: boot():/boot/novaos.elf\n    resolution: 800x600x32\n    cmdline: '+scenario+'\n')
 shutil.copytree(ROOT/'novaOS/licenses',stage/'licenses')
 iso=out/'boot.iso'
 subprocess.run(['xorriso','-as','mkisofs','-R','-J','-V','NOVAOS','-e','boot/esp.bin','-no-emul-boot','-efi-boot-part','--efi-boot-image','--protective-msdos-label','-o',str(iso),str(stage)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 assert subprocess.check_output(['/usr/bin/tar','-xOf',iso,'boot/novaos.elf'])==Path(kernel).read_bytes()
 inputs={str(p.relative_to(stage)):digest(p) for p in stage.rglob('*') if p.is_file()}
 save(out/'image.json',dict(sha256=digest(iso),inputs=inputs));shutil.rmtree(stage)
 return iso
