# SPDX-License-Identifier: MIT
"""Prévol du laboratoire fermé. Aucun envoi réseau, aucun disque physique."""
import ctypes
import socket


def verifier():
    # Une liaison éphémère de boucle locale doit être interdite par le
    # profil ajouté au processus. Aucun listen, connect, ni paquet IP.
    for famille, adresse in ((socket.AF_INET,"127.0.0.1"),(socket.AF_INET6,"::1")):
        try:
            with socket.socket(famille) as s:
                s.bind((adresse,0))
        except PermissionError:
            continue
        raise RuntimeError("Confinement IP non établi")
    a,b=socket.socketpair(socket.AF_UNIX)
    with a,b:
        a.sendall(b"local")
        if b.recv(5)!=b"local":
            raise RuntimeError("Liaison privée indisponible")


def restreindre():
    # Seulement dans le processus jetable du démarrage, après prise du
    # verrou et contrôle de la charge par ps. Son enfant QEMU en hérite.
    profil = br'''
    (version 1)
    (allow default)
    (deny network-inbound network-outbound network-bind (local ip) (remote ip))
    (deny file-read* file-write* (regex #"^/dev/r?disk"))
    '''
    lib = ctypes.CDLL("/usr/lib/libsandbox.dylib")
    lib.sandbox_init.argtypes = (ctypes.c_char_p, ctypes.c_uint64, ctypes.POINTER(ctypes.c_char_p))
    lib.sandbox_init.restype = ctypes.c_int
    erreur = ctypes.c_char_p()
    if lib.sandbox_init(profil, 0, ctypes.byref(erreur)):
        raise RuntimeError("Confinement Darwin indisponible", erreur.value)
    verifier()


if __name__ == "__main__":
    restreindre()
