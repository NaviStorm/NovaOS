"""Pilote la console série de nsh. Les commandes sont saisies après le démarrage."""
import struct
from threading import Event
from pair_ipv4 import LOCAL, PEER, Pair, receive
from pair_config import addr, pcap, record
from pair_socle import echo


class SilentPeer(Pair):
    def run(self):
        try:
            with self.sock.makefile("rb") as stream, pcap(self.out / "pair.pcap.gz") as capture:
                while (frame := receive(stream)) is not None:
                    record(capture, frame)
                    self.frames += 1
        except Exception as error:
            self.error = repr(error)


class AddressPeer(Pair):
    """Sonder les anciennes et nouvelles adresses après leur publication par nsh."""
    def __init__(self, sock, out, cas):
        super().__init__(sock, out, cas)
        self.configured = Event()
        self.answered = Event()

    def run(self):
        try:
            with self.sock.makefile("rb") as stream, pcap(self.out / "pair.pcap.gz") as capture:
                if not self.configured.wait(45):
                    raise ValueError("nsh n’a pas confirmé les deux nouvelles adresses")
                for last in (1, 4):
                    for family in (4, 6):
                        frame = echo(PEER, LOCAL, addr(family, 2), addr(family, last), False,
                                     17, last, b"nsh-config")
                        record(capture, frame)
                        self.sock.sendall(struct.pack("!I", len(frame)) + frame)
                        self.rx_seul += 1
                while (frame := receive(stream)) is not None:
                    record(capture, frame)
                    self.frames += 1
                    self.octets += len(frame)
                    if self.frames == 2:
                        self.answered.set()
        except Exception as error:
            self.error = repr(error)


def verify_addresses(capture):
    from relire_ipv4 import frames, require
    from relire_socle import Seen, parse

    requests, replies = set(), set()
    packets = list(frames(capture))
    for data in packets:
        observed = parse(data)
        require(isinstance(observed, Seen), "trame ICMP vérifiable")
        family = 4 if len(observed.sip) == 4 else 6
        if observed.op == "request":
            require(observed.src == PEER and observed.dst == LOCAL and observed.sip == addr(family, 2),
                    "origine de la sonde")
            requests.add((family, observed.dip, observed.data))
        else:
            key = (family, observed.sip, observed.data)
            require(observed.op == "reply" and observed.src == LOCAL and observed.dst == PEER
                    and observed.dip == addr(family, 2) and key in requests, "réponse à une sonde capturée")
            replies.add(key)
    expected = {(v, addr(v, n), struct.pack("!HH", 17, n) + b"nsh-config") for v in (4, 6) for n in (1, 4)}
    require(len(packets) == 6 and requests == expected and replies == {e for e in expected if e[1][-1] == 4},
            "seules les deux adresses publiées répondent")


class Dialogue:
    steps = (
        ("netctl show", "192.0.2.1/29"),
        ("netctl address set 192.0.2.4/29", "net1"),
        ("netctl address set 2001:db8:1::4/125", "net1"),
        ("netctl route add 198.51.100.0/24 via 192.0.2.3", "net1"),
        ("netctl route add 2001:db8:2::/64 via 2001:db8:1::3", "net1"),
        ("netctl route show", "2001:db8:2::/64 via 2001:db8:1::3"),
        ("netctl show", "2001:db8:1::4/125"),
        ("netctl route del 198.51.100.0/24", "net1"),
        ("netctl --help", "netctl"),
        ("netctl --version", "netctl"),
        ("exit", ""),
    )

    def __init__(self, script=None, probe=None):
        if script is not None:
            commands=[line for line in script.read_text(encoding="ascii").splitlines() if line.strip()]
            if not commands or commands[-1]!="exit" or any(len(line)>2000 or not line.isprintable() for line in commands):
                raise ValueError("fichier de commandes nsh : lignes ASCII imprimables et exit final requis")
            self.steps=[(command,None) for command in commands]

        self.buf = bytearray()
        self.sent = 0
        self.seen = []
        self.probe = probe

    def advance(self, console):
        try:
            self.buf.extend(console.recv(65536))
        except BlockingIOError:
            pass
        if self.sent >= len(self.steps) or b"nsh> " not in self.buf:
            return
        if self.probe and b"192.0.2.4/29" in self.buf and b"2001:db8:1::4/125" in self.buf:
            self.probe.configured.set()
            if not self.probe.answered.is_set():
                return
        if self.sent:
            self.check_response(bytes(self.buf))
        self.buf.clear()
        command = self.steps[self.sent][0]
        console.sendall(command.encode("ascii") + b"\r")
        self.sent += 1

    def check_response(self, data):
        command, expected = self.steps[self.sent - 1]
        # Écarte la réémission de la ligne saisie par l'éditeur.
        body = data.partition(b"\n")[2].decode(errors="replace")
        if expected is not None and (expected not in body or any(e in body for e in ("erreur :", "error:", "unknown command"))):
            raise ValueError(f"réponse de nsh à {command!r}: {body[:400]!r}")
        self.seen.append(command)

    def verified(self, serial):
        if self.sent != len(self.steps) or len(self.seen) != self.sent-1:
            raise ValueError(f"dialogue incomplet: {self.sent}/{len(self.steps)}")
        if "TCP applications=[Exit(0), Exit(0)]" not in serial:
            raise ValueError("arrêt du shell ou de l'observateur")
        return [cmd for cmd, _ in self.steps]
