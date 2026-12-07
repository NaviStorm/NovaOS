"""Non-régression du lot partagé, vrais appels en EL0/CPL3, firmware contrôlé."""
from paths import ROOT,BUILD,prepare
from exclusive import exclusive
import importlib.util,os,subprocess,sys,time,json,argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--arch", choices=("aarch64","x86_64"), action="append")
parser.add_argument("--ram",type=int,action="append")
options=parser.parse_args()
prepare();os.environ['PYTHONDONTWRITEBYTECODE']='1'
spec=importlib.util.spec_from_file_location('od_qemu_lab',ROOT/'livraison-od-0240/qemu-lab.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
sys.path.insert(0,str(ROOT/'novaOS/tests'));import ipc
out=BUILD/('shared-'+str(time.time_ns()));out.mkdir(mode=0o700)
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
(out/'source.patch').write_bytes(subprocess.check_output(['git','diff','--binary','HEAD'],cwd=ROOT))
lab.save(out/'source.json',dict(commit=revision,patch_sha256=lab.digest(out/'source.patch')))
env=dict(os.environ,CARGO_TARGET_DIR=str(BUILD/'kernel'),RUSTC=subprocess.check_output(['rustup','which','--toolchain','stable','rustc'],text=True).strip(),CARGO_BUILD_JOBS='1',NOVA_RELAIS_TARGET_DIR=str(BUILD/'relay/cargo'))
with exclusive('Qualification noyau pipes deux ISA'):
 (BUILD/'relay').mkdir(exist_ok=True)
 with (out/'relay-build.log').open('wb') as log:subprocess.run(['sh',ROOT/'novaOS/scripts/construire-relais-bootid.sh',BUILD/'relay/BOOTAA64.EFI'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 for arch,target in [('aarch64','aarch64-unknown-none-softfloat'),('x86_64','x86_64-unknown-none')]:
  if options.arch and arch not in options.arch:continue
  dest=out/arch;dest.mkdir(mode=0o700)
  with (dest/'build.log').open('wb') as log:subprocess.run(['rustup','run','stable','cargo','build','-j','1','--offline','--locked','--release','--manifest-path',ROOT/'novaOS/kernel/Cargo.toml','--target',target],cwd=ROOT/'novaOS',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
  kernel=BUILD/'kernel'/target/'release/novaos'
  if arch=='aarch64':assert '/gicv2.rs' in kernel.with_suffix('.d').read_text() and '/gicv3.rs' not in kernel.with_suffix('.d').read_text()
  iso=lab.make_iso(arch,kernel,dest);os.environ['NOVA_KERNEL_ELF']=str(kernel);ipc.BUILD=dest
  try:
   with lab.firmware(arch,dest) as (code,bank,inspect,report):
    def scenario(isa,mode,check,suffix,**kwargs):
     run=dest/suffix.removeprefix('-');run.mkdir();serial=run/'serial.log';args=lab.command(arch,iso,code,bank,int(kwargs['NOVA_RAM']))+['-serial',f'file:{serial}']
     row=dict(command=args,before=inspect(),success=False);report['boots'].append(row)
     with (run/'qemu.log').open('wb') as log,subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT) as vm:
      try:
       check(vm,run,serial)
       text=serial.read_text();assert text.count('IPC flux partiel offre=')==2 and 'IPC flux partiel atomicite=1 retrait=1 canal=1 OK' in text
       row['success']=True
      finally:
       if vm.poll() is None:vm.terminate()
       try:vm.wait(timeout=10)
       except subprocess.TimeoutExpired:vm.kill();vm.wait()
       row['after']=inspect();row['serial_sha256']=lab.digest(serial);lab.save(run/'result.json',row)
    ipc.scenario_vm=scenario
    for ram in options.ram or [384]:
     ipc.campaign(arch,'test',ram=ram);print(arch,ram,'IPC validation OK',flush=True)
  finally:iso.unlink()
print(out,flush=True)
