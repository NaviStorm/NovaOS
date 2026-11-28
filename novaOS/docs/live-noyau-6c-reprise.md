# Phase 6C suspendue le 28 novembre 2026

Reprise uniquement sur autorisation explicite de la MOE. A8 fermé. Base `27533ff3025890d2605d3f63cb6ccaa90a890cee`, branche locale `codex/live-noyau-phase6c`. Le commit intermédiaire porte le titre « boot: NovaOS v0.25.0 phase 6C — point de reprise local ». Sa publication reste suspendue.

Le rapport de clôture consigne les résultats acquis après la reprise autorisée. [Qualification 6C](live-noyau-6c.md)

## Temps et emplacement

Heure de Paris. Début à 19 h 01 min 46 s, arrêt des travaux de développement à 19 h 26 min 36 s, soit 24 min 50 s écoulées. Pour la reprise, 27 minutes sont imputées au budget, sauvegarde comprise et arrondi conservateur. Il reste **93 minutes actives** sur les 120 accordées. La suspension ne consomme pas ce solde.

Worktree indépendant dans `OS-worktrees/live-noyau-phase6c`. Les sorties brutes du banc sont conservées dans `novaOS/build/6c/` de ce worktree, hors Git et hors du temporaire partagé. Elles occupent environ 1,5 Gio. Le contrôle de suspension a relevé 71,98 Gio disponibles, le verrou partagé libre et zéro compilation, recherche ou VM active rattachée à 6C. Les images et répertoires d’archives des phases 6A, 6B et 6B.1 sont restés en place.

## Résultats acquis

- Relevé physique Dynabook 6B.1 consigné dans le README et le registre. Non-régression 6B.1 MSI obligatoire et différée.
- Journal RAM à publication progressive, lu avant l’ordonnanceur et au verdict. QEMU Q35 à 1, 2, 4, 8 et 16 vCPU et refus R05. Export hôte après arrêt du processus QEMU, sept secteurs d’une seule réservation par journal complet. Comparaison des compteurs SATA entre premier EFI et arrêt et contrôle du canari.
- Campagne sur un même disque virtuel, saturation, lecture seule du bail hôte, clone, déconnexion, substitution et interruption de l’exporteur après le premier secteur. Une interruption provoquée de la VM avant l’ordonnanceur a donné un rapport marqué incomplet, récupérable par le banc après arrêt. Refus sur GPT privée de NOVALOGS et sur FAT corrompue, cinq accès hors géométrie refusés, 511 déchirures de préfixe refusées. Les garanties de durabilité physique restent ouvertes.
- Les six régressions SMP ordinaires AArch64 et x86_64 à 1, 2 et 4 vCPU ont réussi. Génération du registre ABI vérifiée et neuf tests ABI réussis. Les nouveaux scripts de laboratoire nécessitent encore une revue finale.
- Les résumés de 14 cas et les trois cas complémentaires, les preuves individuelles, un exemple nominal, un R05 et un journal incomplet sont sauvegardés. Les images et journaux sont synthétiques. [Preuves de suspension](validation/live-noyau-6c/SHA256SUMS)
- Images de laboratoire `normal/novaos-live.img` et `pannes/novaos-live.img`, chacune de 4 005 560 320 octets. Empreintes intégrales relevées par le constructeur respectivement `fd60e7ba8b8d9c59f41ff50a85f201a6828a1bb20c94494d5a4457e1186d45bd` et `b0c38acc645587ec84dfa7798f563e8c8521cba4f454157a2122dffa5bf92f8c`. Ces images sont réservées au laboratoire.

## Point technique et opérations restantes

1. Relire les consignes, le HEAD et le statut de cette branche. Vérifier les preuves par leur manifeste et la réserve disque avant toute reprise. Les résultats ci-dessus ne nécessitent pas un nouveau lancement systématique.
2. Le laboratoire STANDARD observe après ExitBootServices un xHCI arrêté avec BME actif. Sur le profil avec unité VT-d présente, TES vaut zéro au premier EFI, à `nova_start` et à l’arrêt. L’exporteur écrit uniquement après extinction de la VM sur un fichier privé. Le noyau conserve son journal en RAM. Aucun transfert USB natif autorisé et exécuté n’est démontré.
3. Le mécanisme Rust de bornage par rôle dans `boot/live-6c/courtier.rs` est une ébauche non raccordée, sans backend xHCI qualifié. La variante BDS compilée dans `bds/edk/Build/OvmfX64/RELEASE_CLANGDWARF/FV/OVMF_CODE.fd` conserve le vérificateur 5Q. Son démarrage et sa remise après ExitBootServices restent à qualifier. Avant LoadImage, l’adaptateur du banc devra renseigner et contrôler les champs de position et de longueur du PE dans l’ESP réellement relue.
4. `CLE_RECUS_LABO` était absente de l’environnement. La recherche locale autorisée venait de commencer à la demande de la MOE. Aucun chemin ni correspondance de clé publique n’a été confirmé avant suspension. À la reprise, limiter la recherche aux configurations et archives privées 5M/5Q, comparer la partie publique à `boot/diagnostic-5m/autorite-laboratoire.pub` et employer le contrôle historique `cle_autorisee`. Conserver les secrets en place, hors journaux et Git. La MOE interdit une clé de remplacement ou un changement d’autorité sans décision préalable. Si le signataire demeure indisponible, poursuivre la contre-lecture avec la clé publique.
5. L’autorisation A7 ne concerne que le courtier natif sous QEMU. Avant toute commande, démontrer sur le même démarrage la continuité exclusive et fraîche du support après ExitBootServices, les domaines et les pages directionnelles, les permissions exactes des anneaux et la fermeture des transactions héritées. Recouper les secteurs FAT, l’absence d’E/S sur les autres médias et la comptabilité SATA. Lier chaque soumission, FLUSH, relecture et drainage à la même incarnation. En cas de doute, conserver le refus et la quarantaine.
6. Soumettre la politique Rust aux essais hôtes et tester les pertes de bail, transitions, écritures interrompues et reçus contradictoires du futur backend. Achever la revue, les mesures et le rapport. La décision de produire une candidate de capacité Kingston exige la qualification de l’isolation. Réserver le commit final et toute publication à la reprise autorisée du mandat.
