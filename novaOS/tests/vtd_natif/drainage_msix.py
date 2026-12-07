# SPDX-License-Identifier: MIT
"""Oracle hors invité du retrait MSI-X du 82574L Q35, un échange, une IRTE."""
import json


def verifier(o, trace):
    if o.get("msix_fin") != dict(controle=0x4004, pba=0, masques=[1]*5):
        raise ValueError("MSI-X encore actif, non mesuré ou pendant")
    if o.get("reemploi_cpu") != 8:
        raise ValueError("Réemploi non vérifié")
    phases = [l for l in o["noyau"] if l.startswith("VTDM MSI-X ")]
    if phases != ["VTDM MSI-X cause=400000 IRQ=2 IMS=0 PBA=0",
                  "VTDM MSI-X cause=100000 IRQ=4 IMS=0 PBA=0"]:
        raise ValueError("Phases TX/RX absentes ou incohérentes")

    config = "msix_write_config dev e1000e enabled "
    imc = "e1000e_irq_ims_clear_set_imc Clearing IMS bits due to IMC write "
    masque = config+"0 masked 1"
    irq = "vtd_ir_remap_msi (addr 0xfee000b0, data 0x0) -> (addr 0xfee00000, data 0x4056)"
    attendu = [imc+"0xffffffff", masque, config+"1 masked 1", config+"1 masked 0"]
    for cause in ("0x400000", "0x100000"):
        attendu.extend([
            "e1000e_irq_rearm_timer Mitigation timer armed for register 0xE8, delay 2097152 ns",
            "e1000e_irq_msix_notify_vec MSI-X notify vector 0x0", irq,
            "e1000e_irq_msix_notify_postponed_vec Sending MSI-X postponed by EITR[0]",
            irq, imc+cause,
        ])
    attendu.extend([imc+"0xffffffff", masque])
    # La ligne héritée (zéro vers zéro) n'est admise qu'avant le premier masque.
    lignes = [l for l in trace.splitlines()
              if l.startswith(("msix_", "e1000e_irq_", "vtd_ir_remap_msi "))]
    initial = "vtd_ir_remap_msi (addr 0xfee00000, data 0x0) -> (addr 0xfee00000, data 0x0)"
    if lignes[:1] == [initial]:
        lignes.pop(0)
    if lignes != attendu:
        raise ValueError("Ordre des causes, rappels EITR, remappages ou masques MSI-X")


def relire(z):
    verifier(json.loads(z.read("msix/controle.json"))["ovmf"],
             z.read("msix/qemu.log").decode("ascii"))
