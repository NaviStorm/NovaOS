"""Contre-lecture du journal RAM, de la minuterie QEMU et des pixels du BSP."""
import re
import struct

SOURCES = ["aucune", "TSC.15", "PIT0", "RTC"]
ETAPES = ["Config", "Reference", "Mesure 1", "Mesure 2", "IRQ locale", "Verifie"]
ERREURS = ["OK", "source absente", "reference immobile", "APIC immobile",
           "frequence incoherente", "IRQ non recue", "delai expire", "config incompatible"]
ATTENDUES = {5: 1, 6: 2, 7: 3, 8: 4, 9: 5, 10: 6, 11: 7}


def observer(q, d, lire, symboles, injection, flags):
    mesures = struct.unpack("<18Q", lire(d, symboles["NOVA6B1_CAL"], 144))
    mode, caps, source, etape, erreur, hz, a, b, r0, r1, cycles, tsc, apic, us, precedent, irq, attente, attente_us = mesures
    total = int.from_bytes(lire(d, symboles["NOVA6B1_IRQ"], 8), "little")
    lapic = q.call("human-monitor-command", **{"command-line": "info lapic", "cpu-index": 0})
    attendu = ATTENDUES.get(injection, 0)
    if mode != 1 + (flags & 1) or erreur != attendu or caps & 13 != 13:
        raise ValueError(f"Mode, capacités ou motif APIC {mesures}")
    if injection == 12 and (source, precedent) != (3, 2):
        raise ValueError("Le repli RTC attendu n'a pas été observé")
    if not erreur:
        delta = {1: r1-r0, 2: r0-r1, 3: (r1-r0) % 60}[source]
        if min(delta, hz, a-b) <= 0 or etape != 5 or not 2 <= irq <= total:
            raise ValueError(f"Compteurs du calibrage {mesures}")
        if ((a-b)*16*hz//delta, cycles*hz//delta, delta*1_000_000//hz) != (apic, tsc, us):
            raise ValueError("Conversions de fréquence ou de durée")
    if not erreur or injection == 9:
        timer = re.search(r"DCR=0x3 \(divide by 16\) initial_count = (\d+)", lapic)
        lvt = re.search(r"LVTT\s+0x([0-9a-fA-F]+)", lapic)
        if not timer or int(timer[1]) != apic // 16 // 250 or not lvt or int(lvt[1], 16) != (0x300e0 if injection == 9 else 0x200e0):
            raise ValueError("Relecture indépendante QEMU du diviseur, LVT ou compteur programmé")
        if not attente or attente_us != attente * 1_000_000 // tsc:
            raise ValueError("Durée de l'attente IRQ")
    if injection == 8 and "divide by 32" not in lapic:
        raise ValueError("Diviseur modifié non observé par QEMU")
    if injection == 7 and (a or b) or injection == 9 and total:
        raise ValueError("Panne de compteur ou de livraison non observée")
    nom = ["?", "xAPIC", "x2APIC"][mode]
    lignes = [f"{nom} caps {caps:03x} div 16", f"{SOURCES[source]} {hz} Hz {ETAPES[etape]}",
              f"APIC {a:08x} -> {b:08x}", f"Ref A {r0:016x}", f"Ref B {r1:016x}",
              f"LAPIC Hz {apic}", f"TSC Hz {tsc}", f"Duree {us} us IRQ {min(irq,9999)}",
              f"A{erreur:02} {ERREURS[erreur]}", f"Attente TSC {attente:016x}",
              f"Attente {attente_us} us repli A{precedent:02}"]
    return dict(calibrage=mesures, irq_locales=total, lapic_qmp=lapic), lignes
