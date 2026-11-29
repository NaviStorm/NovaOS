"""Read only the operator's foreground tty. Forward QMP key transitions, never serial input."""
import codecs
import os
import select
import sys
import termios
import time
import tty

NAV = {b"[A":"up", b"[B":"down", b"[C":"right", b"[D":"left",
       b"[H":"home", b"[F":"end", b"OH":"home", b"OF":"end",
       b"[1~":"home", b"[3~":"delete", b"[4~":"end", b"[7~":"home", b"[8~":"end"}

def interact(q, console, keys, window=False):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError("La console opérateur exige un terminal au premier plan.")
    fd=sys.stdin.fileno()
    if keys.layout=="fr":
        message=("Saisir dans la fenêtre QEMU. Entrée ici retire le clavier." if window else
                 "Saisie USB HID. Ctrl+] retire le clavier. Ctrl+D ferme une invite vide.")
    else:
        message=("Type in the QEMU window. Press Enter here to withdraw the keyboard." if window else
                 "USB HID input. Ctrl+] withdraws the keyboard. Ctrl+D closes an empty prompt.")
    print(message,flush=True)
    os.write(sys.stdout.fileno(),b"nsh> ")
    old=termios.tcgetattr(fd)
    decoder=codecs.getincrementaldecoder("utf-8")()
    try:
        if not window:
            tty.setraw(fd)
        while not keys.focus.left():
            r,_,_=select.select([fd,console.s],[],[],.25)
            if keys.box.get(0)!=3:
                raise RuntimeError("Le bail du clavier a été interrompu.")
            if console.s in r:
                data=console.s.recv(8192)
                if not data: raise EOFError("Console NovaOS fermée")
                sys.stdout.buffer.write(data); sys.stdout.buffer.flush()
            if fd not in r:
                continue
            byte=os.read(fd,1)
            if window or not byte or byte==b"\x1d":
                break
            if byte==b"\x1b":
                suffix=bytearray()
                while len(suffix)<4 and select.select([fd],[],[],.03)[0]:
                    suffix+=os.read(fd,1)
                    if bytes(suffix) in NAV:break
                key=NAV.get(bytes(suffix))
                if key:keys.chord(key)
                continue
            try:
                for ch in decoder.decode(byte):
                    keys.char(ch)
            except (ValueError,UnicodeError):
                decoder.reset()
                os.write(sys.stdout.fileno(),b"\a")
    finally:
        termios.tcsetattr(fd,termios.TCSANOW,old)
        sys.stdout.buffer.write(b"\r\n");sys.stdout.buffer.flush()

def terminal_result(sock):
    import re
    marker=re.compile(rb"INPUT6D terminal (Ok\(\(\)\)|Err\((\d+)\))\r?\n")
    tail=b""
    shell_status=None
    end=time.monotonic()+15
    while time.monotonic()<end:
        if not select.select([sock],[],[],.2)[0]: continue
        data=sock.recv(1024)
        if not data: break
        window=tail+data
        if status:=re.search(rb"NSH6E exit=(\d+)\r?\n",window):
            shell_status=int(status[1])
        if result:=marker.search(window):
            if result[2] is None:
                return 0
            code=int(result[2])
            if code==shell_status and 1<=code<=255:
                return code
            raise RuntimeError(f"NovaOS terminal refused ({code})")
        tail=window[-64:]
    raise RuntimeError("Le verdict terminal NovaOS manque après le retrait du bail.")
