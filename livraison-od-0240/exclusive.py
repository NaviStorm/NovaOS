"""Exclusion inter-chantiers : propriétaire vivant pendant tous ses enfants."""
import contextlib,datetime,json,os,pathlib,subprocess,sys,select
LOCK=pathlib.Path('/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/.qualification-utilitaires-exclusive.lock')
@contextlib.contextmanager
def exclusive(action):
 from paths import prepare
 prepare()
 # Attente sur événement de suppression, sans scrutation active ni réservation.
 while True:
  try:LOCK.mkdir();break
  except FileExistsError:
   try:fd=os.open(LOCK,os.O_RDONLY)
   except FileNotFoundError:continue
   try:
    queue=select.kqueue()
    try:
     event=select.kevent(fd,filter=select.KQ_FILTER_VNODE,flags=select.KQ_EV_ADD|select.KQ_EV_ONESHOT,fflags=select.KQ_NOTE_DELETE|select.KQ_NOTE_RENAME)
     queue.control([event],1,60)
    finally:queue.close()
   finally:os.close(fd)
 token=json.dumps({'pid':os.getpid(),'start':datetime.datetime.now(datetime.timezone.utc).isoformat(),'utility':'OD','action':action})
 try:
  (LOCK/'owner').write_text(token)
  yield
 finally:
  if (LOCK/'owner').read_text()==token:(LOCK/'owner').unlink();LOCK.rmdir()
if __name__=='__main__':
 try:
  with exclusive(sys.argv[1]):
   child=subprocess.Popen(sys.argv[2:])
   try:code=child.wait()
   except BaseException:
    child.terminate();child.wait();raise
  sys.exit(code)
 except RuntimeError as e:print(e);sys.exit(75)
