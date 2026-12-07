"""Contrôle IPC : distinguer la pagination initiale de toute acquisition de campagne."""

def check_memory(phases, ram_mio):
    initial = phases["init"]
    rest = phases["ipc_repos"]
    # Comparaison de TOUS les compteurs, y compris les pages libres et métadonnées.
    assert rest == phases["ipc_reprise"] == phases["ipc_detruits"], "restitution IPC inexacte"
    for key in ("image", "extra_elf", "video", "ram_video"):
        assert rest[key] == initial[key], ("empreinte initiale modifiée", key)
    for key in ("ipc", "upile", "utilisateur", "processus", "cache", "dma",
                "elf_preparation", "elf_entetes", "meta_actifs", "chargeur"):
        assert rest[key] == 0, ("ressource résiduelle", key, rest[key])
    # Profil ipc-test à un vCPU : coûts permanents constatés sur les deux ISA,
    # dans les témoins 384 Mio du lot OD. Borne de qualification, pas limite ABI.
    # Une page supplémentaire, même acquise avant ipc_repos, doit faire échouer.
    assert rest["tables"] == initial["tables"] + 6, "pagination acquise inattendue"
    assert (rest["kpile"], rest["heap"], rest["buddy"]) == (32, 3, 1), "socle acquis inattendu"
    resident = rest["image"] + rest["tables"] + rest["kpile"] + rest["heap"] + rest["buddy"]
    assert rest["resident"] == resident, "compte résident incohérent"
    assert rest["retenu"] == resident + rest["extra_elf"] + rest["ram_video"], "compte retenu incohérent"
    # Ne soustraire que la pagination déjà présente AVANT les exercices IPC.
    # Toute page de table acquise pendant la campagne reste comptée et bornée.
    assert rest["retenu"] - initial["tables"] <= 2048, "budget hors pagination initiale dépassé"
    if ram_mio <= 384:
        assert rest["retenu"] <= 2048, "plafond historique dépassé"
    assert phases["ipc_saturation"]["ipc"] + 3 <= 128, "quota IPC dépassé"
