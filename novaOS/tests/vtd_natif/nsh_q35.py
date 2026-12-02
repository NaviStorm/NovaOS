"""Console série privée du banc Q35, après la connexion QMP et avant le premier CPU."""
from contextlib import contextmanager, chdir
from threading import Event, Thread
import re
import socket
import time

from qualifier import exiger


@contextmanager
def saisie(run):
    with socket.socket(socket.AF_UNIX) as sock:
        with chdir(run):
            sock.connect('terminal.sock')
        sock.settimeout(.2)
        fini = Event()
        erreurs = []
        preuve = {}

        def conduire():
            try:
                recu = bytearray()
                limite = time.monotonic() + 50
                etape = 0
                while not fini.is_set() and time.monotonic() < limite:
                    try:
                        part = sock.recv(16384)
                    except TimeoutError:
                        continue
                    if not part:
                        break
                    recu.extend(part)
                    exiger(len(recu) < 2 << 20, 'Sortie série excessive')
                    if etape == 0 and b'nsh> ' in recu and len(re.findall(rb'DEBUG pid=\d+ [a-f0-9]{64,}', recu)) >= 2:
                        # Le client ICMP a réellement échangé et vérifié ses compteurs.
                        sock.sendall(b'netctl port\r')
                        etape = 1
                        recu.clear()
                    if etape in (1, 3):
                        texte = recu.replace(b'\r', b'')
                        m = re.search(rb'net1 [^\n]*? [0-9]+ Mb/s (?:full|half)-duplex \| RX 1 TX 1\n', texte)
                        if m and b'nsh> ' in texte[m.end():]:
                            if etape == 3:
                                exiger(preuve['sortie'] == m[0].decode(), 'Compteurs modifiés après refus')
                                preuve['commandes'] = ['netctl port', 'netctl address set 192.0.2.4/29',
                                                       'netctl port', 'exit']
                                sock.sendall(b'exit\r')
                                return
                            preuve['sortie'] = m[0].decode()
                            sock.sendall(b'netctl address set 192.0.2.4/29\r')
                            etape = 2
                            recu.clear()
                    if etape == 2 and b'error: access denied (5)\nnsh> ' in recu.replace(b'\r', b''):
                        preuve['configuration_refusee'] = True
                        sock.sendall(b'netctl port\r')
                        etape = 3
                        recu.clear()
                raise ValueError(f'Console nsh incomplète à l’étape {etape}')
            except Exception as e:
                erreurs.append(e)

        lecteur = Thread(target=conduire)
        lecteur.start()
        try:
            yield preuve
        finally:
            fini.set()
            lecteur.join()
        if erreurs:
            raise erreurs[0]
        exiger(preuve.get('configuration_refusee') and preuve.get('commandes'), 'Dialogue nsh incomplet')
