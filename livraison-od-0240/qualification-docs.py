"""ARC-026 OD sur le nsh ordinaire : quatre profils P9, aucune écriture documentaire."""
from paths import ROOT,BUILD,prepare
from exclusive import exclusive
import importlib.util,os,subprocess,sys,time,json,socket
from types import SimpleNamespace
prepare()
spec=importlib.util.spec_from_file_location('od_qemu_lab',ROOT/'livraison-od-0240/qemu-lab.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
sys.path.insert(0,str(ROOT/'novaOS/scripts'));import session_cli,bloc_qemu
session_cli.HOST=BUILD/'fs-host/aarch64-apple-darwin/release/novafs'
sys.path.insert(0,str(ROOT/'novaOS/tests'));from demarrage import qmp
sys.path.insert(0,str(ROOT/'novaOS/user/novaauth/service'));from paquet_qemu import Serial
out=BUILD/('docs-'+str(time.time_ns()));out.mkdir(mode=0o700)
with exclusive('Documentation OD nsh ordinaire FR/EN quatre profils P9'):
 for arch,target in [('aarch64','aarch64-unknown-none-softfloat'),('x86_64','x86_64-unknown-none')]:
  dest=out/arch;dest.mkdir(mode=0o700);kernel=__import__('pathlib').Path(os.environ.get('OD_DOC_KERNEL_DIR',str(BUILD/'kernel')))/target/'release/novaos'
  iso=lab.make_iso(arch,kernel,dest,'cli')
  try:
   with lab.firmware(arch,dest) as (code,bank,inspect,report):
    for sector in [512,4096]:
     run=dest/str(sector);run.mkdir();disk=run/'p9.raw';session_cli.fixture_p9(disk,sector)
     row=dict(source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),manual_sha256={lang:lab.digest(ROOT/'livraison-od-0240'/name) for lang,name in [('fr','man-od.md'),('en','man-od.en.md')]},arch=arch,sector=sector,before=inspect(),tests=[],success=False,kernel_sha256=lab.digest(kernel));report['boots'].append(row)
     a,b=socket.socketpair();channel=a.makefile('rwb',buffering=0);monitor=SimpleNamespace(stdin=channel,stdout=channel)
     args=lab.command(arch,iso,code,bank,384,2)+bloc_qemu.command(arch,sector,disk)[2:]+['-serial','stdio','-chardev',f'socket,id=proof,fd={b.fileno()}','-mon','chardev=proof,mode=control'];row['command']=args
     with (run/'serial.log').open('wb') as trace,subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0,pass_fds=(b.fileno(),)) as vm:
      b.close();term=Serial(vm,trace)
      try:
       qmp(monitor,'qmp_capabilities');term.expect(rb'nsh> ',seconds=90)
       def snapshot():
        d,=[d for d in qmp(monitor,'query-blockstats') if d['device']=='d']
        return {k:d['stats'][k] for k in ('wr_operations','wr_bytes','flush_operations')}
       before=snapshot()
       for _ in range(15):
        time.sleep(2);now=snapshot()
        if now==before:break
        before=now
       else:raise AssertionError('Écritures de fond non stabilisées')
       row['p9_before']=before
       for tag,fr in [('en',False),('fr-CA',True),('fr-zzzzz',False)]:
        rc,_=term.command('export LANG='+tag);assert rc==0
        for option,expected in [('--help','Usage : od' if fr else 'Usage: od'),('--version','od (NovaOS) 0.24.0')]:
         rc,text=term.command('od '+option+' absent');assert rc==0 and expected.encode() in text
         row['tests'].append(dict(command='od '+option+' absent',language=tag,status=rc))
        start=term.offset;term.submit('man od; echo NXR_$?__FIN');term.expect('q quitter'.encode() if fr else b'q quit  / search')
        assert '# od'.encode() in term.data[start:term.offset]
        term.send(b'q');m=term.expect(rb'NXR_(\d+)__FIN\r?\n');term.expect(rb'nsh> ');assert m[1]==b'0'
        row['tests'].append(dict(command='man od',language=tag,status=0))
       row['p9_after']=snapshot();assert row['p9_after']==row['p9_before']
       term.send(b'exit\n');term.expect(rb'absents=0x0 muets=0x0');row['success']=True
      finally:
       if vm.poll() is None:vm.terminate()
       try:vm.wait(timeout=10)
       except subprocess.TimeoutExpired:vm.kill();vm.wait()
       channel.close();a.close();b.close();row['after']=inspect();row['serial_sha256']=lab.digest(run/'serial.log');lab.save(run/'result.json',row)
       row['p9_final_sha256']=lab.digest(disk);disk.unlink();row['temporary_disk_removed']=True;lab.save(run/'result.json',row)
     print(arch,sector,len(row['tests']),'consultations OK, écritures P9=0',flush=True)
  finally:iso.unlink()
print(out,flush=True)
