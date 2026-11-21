import pathlib,subprocess,sys,os
root=pathlib.Path(sys.argv[1])
# La compilation et ses essais partagent le même verrou : aucune preuve périmée.
env=dict(os.environ,CARGO_TARGET_DIR=str(root/'build/od-cargo'))
subprocess.run(['cargo','build','-j','1','--locked','--release','--manifest-path',str(root/'components/od/Cargo.toml')],env=env,check=True)
subprocess.run([sys.executable,str(root/'livraison-od-0240/artifacts.py'),'record',str(root/'build/od-cargo/release/od')],env=env,check=True)
subprocess.run(['cc','-dynamiclib','-O2',str(root/'livraison-od-0240/io-fault.c'),'-o',str(root/'build/od-write-fault.dylib')],check=True)
failed=False
for name in ['differential.py','io-checks.py']:
 failed |= subprocess.run([sys.executable,str(root/'livraison-od-0240'/name),str(root)]).returncode!=0
sys.exit(failed)
