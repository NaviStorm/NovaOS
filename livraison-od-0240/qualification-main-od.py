"""Qualification de la disponibilité OD sur main exact, sans aucun correctif noyau."""
from paths import ROOT, BUILD, prepare
from exclusive import exclusive
import hashlib, importlib.util, json, os, pathlib, subprocess, sys, tarfile, time, tempfile
prepare()
REVISION='e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9'
spec=importlib.util.spec_from_file_location('od_qemu_lab',ROOT/'livraison-od-0240/qemu-lab.py')
lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
sys.path.insert(0,str(ROOT/'novaOS/scripts'))
import session_cli,bloc_qemu
session_cli.HOST=BUILD/'fs-host/aarch64-apple-darwin/release/novafs'

def chunked_fixture(path,sector,*,extra_files=()):
    # Même volume fictif, écritures de 64 Kio au plus : contrat de l'outil hôte.
    commands=['mkdir /documents']
    files=[('/documents/exemple.txt',session_cli.EXAMPLE),('/lignes',session_cli.LONG),('/controle',session_cli.BINARY),*extra_files]
    for name,data in files:
        commands.append('create '+name)
        commands.extend(f'write {name} {offset} {data[offset:offset+65536].hex()}' for offset in range(0,len(data),65536))
    commands.extend('mkdir /'+'/'.join(['p']*depth)for depth in range(1,33))
    assert all(len(line.encode())+1<=132200 for line in commands)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.od-main-fixture-')as image:
        subprocess.run([session_cli.HOST,'script','512',str(sector)],input=('\n'.join(commands)+'\n').encode(),stdout=image,check=True)
        image.flush();os.link(image.name,path)
    lab.save(path.parent/'fixture-inputs.json',{name:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())for name,data in files})
session_cli.fixture=chunked_fixture
sys.path.insert(0,str(ROOT/'novaOS/user/novaauth/service'))
from paquet_qemu import Serial
out=BUILD/('od-main-'+str(time.time_ns()));out.mkdir(mode=0o700)
(out/'harness-source.py').write_bytes(pathlib.Path(__file__).read_bytes())
with exclusive('OD sur main exact, deux architectures sans lot IPC'):
    reused=os.environ.get('OD_MAIN_SOURCE')
    source=pathlib.Path(reused)if reused else out/'source'
    if not reused:
        source.mkdir()
        with subprocess.Popen(['git','archive',REVISION,'novaOS','novaFS','components'],cwd=ROOT,stdout=subprocess.PIPE) as archive:
            with tarfile.open(fileobj=archive.stdout,mode='r|') as bundle:bundle.extractall(source,filter='data')
            assert archive.wait()==0
    inputs={str(p.relative_to(source)):lab.digest(p) for p in source.rglob('*') if p.is_file()}
    if reused:
        prior=json.loads((source.parent/'sources.json').read_text())
        assert prior['commit']==REVISION and prior['patches']==[] and prior['sha256']==inputs
    assert 'IPC_PIPE_READ' not in (source/'novaOS/abi/native.rs').read_text()
    lab.save(out/'sources.json',dict(commit=REVISION,patches=[],sha256=inputs))
    env=dict(os.environ,CARGO_TARGET_DIR=str(source.parent/'cargo'),CARGO_BUILD_JOBS='1',RUSTC=subprocess.check_output(['rustup','which','--toolchain','stable','rustc'],text=True).strip(),PYTHONDONTWRITEBYTECODE='1')
    for arch,target in [('aarch64','aarch64-unknown-none-softfloat'),('x86_64','x86_64-unknown-none')]:
        dest=out/arch;dest.mkdir(mode=0o700)
        with (dest/'build.log').open('wb') as log:
            subprocess.run(['rustup','run','stable','cargo','build','-j','1','--offline','--locked','--release','--manifest-path',source/'novaOS/kernel/Cargo.toml','--target',target],cwd=source/'novaOS',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        assert all(lab.digest(source/p)==h for p,h in inputs.items()),'Source modifiée pendant la construction'
        kernel=source.parent/'cargo'/target/'release/novaos'
        elf=BUILD/'od-native'/target/'release/od';packet=BUILD/'od-qemu-fixtures-4879391f'/(arch+'.nxp')
        iso=lab.make_iso(arch,kernel,dest,'cli')
        row=dict(main_commit=REVISION,source_patches=[],architecture=arch,sector=512,kernel_sha256=lab.digest(kernel),elf_sha256=lab.digest(elf),packet_sha256=lab.digest(packet),iso_sha256=lab.digest(iso),tests=[],success=False,od_execution_qualified=False)
        disk=dest/'p9.raw'
        try:
            session_cli.fixture_p9(disk,512,extra_files=[('/od',elf.read_bytes()),('/od.nxp',packet.read_bytes())])
            row['p9_initial_sha256']=lab.digest(disk)
            with lab.firmware(arch,dest) as (code,bank,inspect,firmware):
                row['firmware_before']=inspect();firmware['boots'].append(row)
                argv=lab.command(arch,iso,code,bank,384,2)+bloc_qemu.command(arch,512,disk)[2:]+['-serial','stdio']
                row['command']=argv
                with (dest/'serial.log').open('wb') as log,subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0) as vm:
                    term=Serial(vm,log)
                    try:
                        term.expect(rb'nsh> ',seconds=90)
                        status,text=term.command('cat /documents/exemple.txt')
                        assert status==0 and b'NovaOS' in text,'Témoin fichier P9 refusé'
                        row['tests'].append(dict(command='cat /documents/exemple.txt',status=status,control_pass=True))
                        for command in ['ls /','od --version','od -An -tx1 -N1 /documents/exemple.txt','/od --version','od --help','man od']:
                            status,text=term.command(command)
                            row['tests'].append(dict(command=command,status=status,output=text.hex()))
                        assert row['tests'][1]['status']==0
                        assert all(r['status']==127 for r in row['tests'][2:5]),'Résolution métier inattendue : examiner la preuve'
                        term.send(b'exit\n');term.expect(rb'absents=0x0 muets=0x0')
                        row.update(success=True,blocking_interface='nsh main ne résout pas les ELF installés hors catalogue ; lancement OD indisponible',od_execution_qualified=False)
                    except (AssertionError,TimeoutError,EOFError,OSError) as e:row['error']=repr(e)
                    finally:
                        if vm.poll() is None:vm.terminate()
                        try:vm.wait(timeout=15)
                        except subprocess.TimeoutExpired:vm.kill();vm.wait()
                row['firmware_after']=inspect();row['serial_sha256']=lab.digest(dest/'serial.log')
        finally:
            if disk.exists():row['p9_final_sha256']=lab.digest(disk);disk.unlink()
            iso.unlink();row['temporary_disks_removed']=not disk.exists();lab.save(dest/'results.json',row)
        print(arch,'contrôle main',row['success'],'OD exécuté',row['od_execution_qualified'],row.get('error',''),flush=True)
        if not row['success']:raise SystemExit(1)
    lab.save(out/'verification.json',dict(main_commit=REVISION,source_unchanged=all(lab.digest(source/p)==h for p,h in inputs.items()),od_ordinary_delivery=False,architectures=['aarch64','x86_64']))
print(out,flush=True)
