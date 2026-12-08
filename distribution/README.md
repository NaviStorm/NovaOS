# Distribution NovaOS

Dès la pré-stable autonome v0.30.0, archiver par ISA les anciens exécutables, SDK et manifestes de symboles et les rejouer sans recompilation. Publier les notes, migrations et dépréciations FR/EN. Rapprocher l’installation physique, le redémarrage de l’image auto-compilée et les résultats du même candidat. [Portes du jalon](../novaOS/docs/reconciliation-v0300/jalon-prestable.md) · [Contrats et critères de distribution](../novaOS/docs/api-publiques/recette.md)

Les noyaux et les ISO de développement AArch64 et x86_64 construits depuis `main` affichent 0.20.0 après l’intégration des deux phases Rust. Le jalon NovaOS v0.20.0 est clos avec la livraison du SDK Rust natif `nova-system` 0.2.0. Les images ordinaires utilisent VirtIO-blk avec polling. Le banc de qualification Rust ajoute son application externe au catalogue par la feature explicite `thread-probe`. [Qualification du SDK](../novaOS/docs/rust-sdk-phase2-v0.20.0.md) · [Périmètre de clôture](../novaOS/docs/cloture-rust-v0.20.0.md)

L’archive UTM distribuée fournit l’installateur NovaOS v0.17.0 AArch64 pour UTM 5.0.8 à un vCPU avec le shell de scripts, l’éditeur `vi` et NovaFS v0.9.13 P9. L’archive contient le support QCOW2 en lecture seule et le firmware expérimental propre à chaque VM. [Télécharger l’image](images/novaos-0.17.0-utm-aarch64.tar.gz) · [Créer la VM et installer NovaOS](../novaOS/docs/fusion-smp-v0.17.0.md#installation-dans-utm)

| Emplacement | Usage |
|---|---|
| `manifests/` | Sélection et versions des composants à livrer. |
| `images/` | Image de livraison UTM AArch64. |
| `scripts/` | Assemblage et validation des livraisons. |
| `sdk/` | SDK Rust natif 0.2.0 et son empreinte. |

L’archive source du SDK fournit la crate `nova-system` 0.2.0, un exemple à deux threads, son verrou Cargo, le script de liaison et la documentation pour construire hors du dépôt. Vérifier cette publication avec `python3 -B distribution/scripts/sdk_rust.py --check` dans un export isolé du [commit de livraison](https://github.com/NaviStorm/NovaOS/tree/0d5808c80bdc948f298d3a8e308954b110fbab3f). Ne pas régénérer ce paquet depuis les sources courantes. Voir le [rejeu 03C](../components/raccordement/novasdk/retrait/replay.md). [Archive du SDK](sdk/nova-system-0.2.0.tar.gz) · [SHA-256](sdk/nova-system-0.2.0.tar.gz.sha256) · [Guide de compilation](../novaOS/docs/sdk-rust-v0.20.0.md) · [Contrat public](../novaOS/docs/contrat-public-rust-v0.20.0.md) · [Manifeste officiel](manifests/novaos-0.20.0-sdk.json)

Le projet de distribution prévoit une ISO UEFI x86_64 et une IMG UEFI AArch64, avec essais de démarrage dans QEMU et vérification de compatibilité UTM. Le modèle hybride immuable séparera le système livré des données modifiables. Les mises à jour atomiques et signées et le retour à une version précédente restent à concevoir et à valider.

Le Makefile de NovaOS produit également les deux ISO de développement dans `novaOS/build/`. [Démarrage des images actuelles](../novaOS/README.md)

La livraison précédente de référence est [l’image v0.16.6](images/novaos-0.16.6-utm-aarch64.tar.gz). Les livraisons précédentes restent accessibles pour vérifier les images P9 et les anciens shells. [Archive v0.16.0 avec vi](images/novaos-0.16.0-vi-utm-aarch64.tar.gz) · [Archive v0.16.0 antérieure à vi](images/novaos-0.16.0-utm-aarch64.tar.gz) · [Archive v0.15.1](images/novaos-0.15.1-utm-aarch64.tar.gz) · [Qualification v0.15.1](../novaOS/docs/cli-v0.15.1.md) · [Archive v0.15.0](images/novaos-0.15.0-utm-aarch64.tar.gz) · [Qualification de l’installation GPT](../novaOS/docs/installer-v0.15.0.md)
